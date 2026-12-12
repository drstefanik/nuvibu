from contextlib import contextmanager
from pathlib import Path
import re

import pytest

import app.main as main
from app.database import get_db
from app.models import AssetKind, Episode, Job
from app.providers.elevenlabs import build_music_v2_composition_plan
from app.services.pipeline import PipelineService
from app.services.prompts import generate_storyboard
from app.services.safety import review_episode
from app.services.starter_songs import starter_script
from app.services.studio import STARTERS, guided_brief
from tests.test_auth import configured_client
from tests.test_web_controls import _login


ORIGIN = {"origin": "http://testserver"}


@pytest.fixture
def studio(tmp_path, monkeypatch):
    with configured_client(tmp_path, monkeypatch) as client:
        monkeypatch.setattr(main.settings, "provider_mode", "mock")
        monkeypatch.setattr(main.settings, "storage_root", tmp_path / "media")
        main.settings.ensure_directories()
        _login(client)
        yield client


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("starter", STARTERS)
def test_starter_lyrics_and_storyboard(starter, language):
    for seconds in (15, 30, 45, 60, 75, 120, 160, 180):
        payload, look = guided_brief("", starter_id=starter, language=language, duration_seconds=seconds)
        episode = Episode(**payload.model_dump(), concept_json={"starter": starter, "guided": True})
        episode.lyrics_text, episode.concept_json["starter_plan"] = starter_script(episode)
        episode.storyboard_json = generate_storyboard(episode)
        result = review_episode(episode, include_media=False)
        assert result.passed, (seconds, result.findings)
        assert sum(scene["duration_seconds"] for scene in episode.storyboard_json) == seconds
        assert all(scene["lyric_cue"] in episode.lyrics_text for scene in episode.storyboard_json)
        if seconds == 75:
            assert len({scene["action"] for scene in episode.storyboard_json}) == 10
        assert look == STARTERS[starter].look
        if starter == "wimbledon-tennis-v1":
            assert episode.featured_characters == ["Emma", "Ace"]
            assert all("Ace" in scene["action"] for scene in episode.storyboard_json)


def test_quick_create_and_two_free_steps(studio):
    response = studio.post("/episodes/quick", data={"starter_id": "nanna-arcobaleno-v1"},
                           headers={**ORIGIN, "x-studio-form": "1"})
    assert response.status_code == 200
    url = response.json()["next"]
    assert url.startswith("/episodes/")
    page = studio.get(url)
    assert 'data-current="lyrics-review"' in page.text
    assert "3/3 completo" in page.text
    assert "Nanna stellata" in page.text
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        episode = db.get(Episode, url.rsplit("/", 1)[1])
        service = PipelineService(db, main.settings)
        assert episode.bpm == 72
        assert "rassicurante" in episode.music_direction
        assert "robot" not in episode.music_direction.lower()
        assert service.reference_pack_complete(episode)
        assert not service.content_is_approved(episode, "lyrics")
        song = episode.lyrics_text
        assert "Nuvi" in song
    saved = studio.post(url + "/lyrics/approve", headers=ORIGIN, data={
        "lyrics_text":song, "prepare_storyboard":"true"
    })
    assert 'data-current="storyboard-review"' in saved.text
    assert saved.text.count('name="scene_action"') == 10
    reviewed = studio.post(url + "/storyboard/approve", headers=ORIGIN)
    assert 'data-current="music-review"' in reviewed.text
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        episode = db.get(Episode, url.rsplit("/", 1)[1])
        assert episode.actual_cost_usd == 0
        assert not any(a.kind in {AssetKind.MUSIC, AssetKind.VIDEO_SCENE} for a in episode.assets)
    # A revision must invalidate the old approvals and storyboard.
    revised = studio.post(url + "/lyrics", headers=ORIGIN, data={"lyrics_text": song.replace("Luna", "Lunetta")})
    assert 'data-current="lyrics-review"' in revised.text
    assert "3/3 completo" in revised.text
    assert 'name="scene_action"' not in revised.text


def test_freeform_idea_custom_lyrics_and_validation(studio):
    payload = {"idea": "Emma culla le stelle", "lyrics": "[Strofa]\nStelle, chiudete gli occhi con me!",
               "title": "Tra le nuvole", "duration_seconds": "64"}
    page = studio.post("/episodes/quick", data=payload, headers=ORIGIN)
    assert page.status_code == 200
    assert "Tra le nuvole" in page.text
    assert "Stelle, chiudete gli occhi" in page.text
    assert "1:04" in page.text
    for changes in ({"age_min_months":28, "age_max_months":18}, {"idea":"  "},
                    {"starter_id":"unknown"}, {"look_id":"other"},
                    {"duration_seconds":200}, {"bpm":150}, {"lyrics":"[Intro senza nessun verso]"}):
        response = studio.post("/episodes/quick", data={**payload, **changes}, headers=ORIGIN)
        assert response.status_code == 400
    assert studio.get("/").text.count('class="episode-card"') == 1


def test_production_autostart_never_enqueues_paid_steps(studio, monkeypatch):
    dispatched = []
    monkeypatch.setattr(main.settings, "app_env", "production")
    monkeypatch.setattr(main.settings, "provider_mode", "live")
    monkeypatch.setattr(main.settings, "app_base_url", "http://testserver")
    monkeypatch.setattr(main, "dispatch_worker_job", lambda settings, job_id: dispatched.append(job_id) or 'op')
    page = studio.post("/episodes/quick", data={"idea":"Emma impara i colori con i palloncini"}, headers=ORIGIN)
    assert page.status_code == 200
    url = page.url.path
    assert len(dispatched) == 1 and f'data-job="{dispatched[0]}"' in page.text
    assert studio.get("/api/jobs/" + dispatched[0]).json()["retryable"] is False
    def run_job(index, expected):
        with contextmanager(main.app.dependency_overrides[get_db])() as db:
            job = db.get(Job, dispatched[index])
            assert job.payload_json["through_step"] == expected
            service = PipelineService(db, main.settings)
            service.process_job(job)
            assert job.status.value == "succeeded"
            return db.get(Episode, job.episode_id).lyrics_text
    lyrics = run_job(0, "lyrics")
    page = studio.post(url + "/lyrics/approve", data={"lyrics_text": lyrics, "prepare_storyboard":"true"}, headers=ORIGIN)
    assert page.status_code == 200
    assert len(dispatched) == 2
    run_job(1, "storyboard")
    for step in ("music", "qc"):
        assert studio.post(url + "/run", data={"through_step":step}, headers=ORIGIN).status_code in (400,409)
    assert len(dispatched) == 2


def test_deploy_requires_explicit_import_and_checks_current_catalog():
    release = (Path(__file__).parents[1] / "deploy/cloud-run.sh").read_text()
    optional = release.split('if [[ "${IMPORT_WIMBLEDON_EPISODE:-0}" == "1" ]]; then')[1].split("\nfi\n")[0]
    assert 'gcloud run jobs execute "${EDITORIAL_RELEASE_JOB}"' in optional
    assert release.count('gcloud run jobs execute "${EDITORIAL_RELEASE_JOB}"') == 1
    checked = re.search(r"expected = \{([^}]+)\}", release).group(1)
    assert set(re.findall(r'"([^"]+)"', checked)) == set(STARTERS)


def test_lullaby_keeps_a_quiet_arrangement():
    payload, look = guided_brief("Emma canta una ninna nanna")
    assert look == "emma-starry-bedtime-v1"
    assert payload.bpm == 72
    plan = build_music_v2_composition_plan(
        lyrics="[Ritornello]\nDormi stella, dormi un po’\n[Finale]\nOra chiudi gli occhi",
        music_direction=payload.music_direction, bpm=payload.bpm, duration_seconds=75,
    )
    styles = " ".join(tag for chunk in plan["chunks"] for tag in chunk["positive_styles"])
    assert "quiet lullaby" in styles and "quiet bedtime ending" in styles
    assert "celebratory" not in styles and "stronger rhythm" not in styles


def test_full_guided_session_in_mock_mode(studio):
    """Run the same actions as the browser through review, including the MP4."""
    page = studio.post("/episodes/quick", data={
        "starter_id": "wimbledon-tennis-v1", "duration_seconds": "30",
    }, headers=ORIGIN)
    assert page.status_code == 200
    url = page.url.path
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        song = db.get(Episode, url.rsplit("/", 1)[1]).lyrics_text
    actions = [
        ("/lyrics/approve", {"lyrics_text": song, "prepare_storyboard": "true"}, "storyboard-review"),
        ("/storyboard/approve", {}, "music-review"),
        ("/run", {"through_step": "music", "confirm_cost": "true"}, "character-reference"),
        ("/run", {"through_step": "qc", "confirm_cost": "true"}, "final-review"),
    ]
    for action, data, step in actions:
        page = studio.post(url + action, data=data, headers=ORIGIN)
        assert page.status_code == 200, page.text[:300]
        assert f'data-current="{step}"' in page.text
    assert "Scarica video completo" in page.text
    assert "Scarica Short" in page.text
    assert page.text.count('class="thumbnail-choice') == 4
    response = studio.post(url + "/approve", headers=ORIGIN)
    assert response.status_code == 200
    assert "Approvato" in response.text
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        episode = db.get(Episode, url.rsplit("/", 1)[1])
        assert episode.actual_cost_usd == 0
        assert not episode.publish_records
