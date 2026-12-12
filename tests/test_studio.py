from contextlib import contextmanager
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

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


def photo_package(*, missing=False, bad_cue=False, bad_image=False):
    root = Path(__file__).resolve().parents[1] / "reference-packs" / "la-fattoria"
    package = BytesIO()
    lines = ["Emma vede un pulcino.", "Emma saluta il pulcino."]
    cues = [
        {"word": "pulcino", "action": "Emma guarda il piccolo pulcino.",
         "shot": "Primo piano", "lyric_cue": line}
        for line in lines
    ]
    if bad_cue:
        cues[1]["lyric_cue"] = "Una frase assente dal testo."
    with ZipFile(package, "w") as archive:
        archive.writestr("episodio.json", json.dumps({
            "version": 1, "cover": 2,
            "episode": {"title": "Una visita", "theme": "storia_musicale",
                        "hook": "Una visita in fattoria", "duration_seconds": 16},
            "lyrics": "[Intro]\n" + "\n".join(lines), "scenes": cues,
        }))
        archive.write(root / "02-amici-episodio.png", "scene/01.png")
        if not missing:
            data = (root / "03-mondo-episodio.png").read_bytes()
            archive.writestr("scene/02.png", data[:100] if bad_image else data)
        archive.writestr("../unused.txt", "This member must not be extracted")
    return {"package": ("story.zip", package.getvalue(), "application/zip")}


def test_photo_story_import_and_local_render(studio, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A photo story must never instantiate a video provider")

    monkeypatch.setattr("app.services.pipeline.get_video_provider", forbidden)
    page = studio.post("/episodes/import", files=photo_package(), headers=ORIGIN)
    assert page.status_code == 200 and "Vedi le immagini (2)" in page.text
    url = page.url.path
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        ep = db.get(Episode, url.rsplit("/", 1)[1])
        service = PipelineService(db, main.settings)
        assert not ep.jobs and not service.content_is_approved(ep, "lyrics")
        assert ep.photo_story and service.reference_pack_complete(ep)
        assert not service.reference_images(ep)
        assert not service.reference_pack_mutable(ep)
        monkeypatch.setattr(main.settings, "provider_mode", "live")
        assert service.estimate_cost(ep) == service.estimate_music_cost(ep)
        monkeypatch.setattr(main.settings, "provider_mode", "mock")
        song = ep.lyrics_text
        cover = next(a for a in ep.assets if a.kind == AssetKind.PHOTO and a.selected)
        assert cover.variant == 2
        assert f"/assets/{cover.id}" in studio.get("/").text

    revised = song + "\nCiao, ciao!"
    scene_page = studio.post(url + "/lyrics/approve", headers=ORIGIN, data={
        "lyrics_text": revised, "prepare_storyboard": "true",
    })
    assert scene_page.text.count('class="story-photo"') == 2
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        ep = db.get(Episode, url.rsplit("/", 1)[1])
        service = PipelineService(db, main.settings)
        assert ep.lyrics_text == revised
        assert ep.storyboard_json[0]["shot"] == "Primo piano"
        assert "3D animation" not in ep.storyboard_json[0]["prompt"]
        service.generate_scenes(ep)
        service.generate_scenes(ep)
        clips = service._valid_assets(ep, AssetKind.VIDEO_SCENE)
        assert [a.variant for a in clips] == [1, 2]
        assert all(a.provider == "local-photo" and a.cost_usd == 0 for a in clips)
        Path(service._assets(ep, AssetKind.PHOTO)[0].path).unlink()
        assert not service.reference_pack_complete(ep)
        with pytest.raises(RuntimeError, match="manca"):
            service.generate_scenes(ep)


@pytest.mark.parametrize("problem", ["missing", "bad_cue", "bad_image", "malformed"])
def test_invalid_photo_package_leaves_no_draft(studio, problem):
    files = ({"package": ("test.zip", b"invalid data")} if problem == "malformed" else
             photo_package(**{problem: True}))
    response = studio.post("/episodes/import", files=files, headers=ORIGIN)
    assert response.status_code == 400
    assert 'class="episode-card"' not in studio.get("/").text
    assert not list(main.settings.asset_dir.iterdir())


def cartoon_package(problem=""):
    data = photo_package()["package"][1]
    package = BytesIO()
    with ZipFile(BytesIO(data)) as original, ZipFile(package, "w") as archive:
        manifest = json.loads(original.read("episodio.json"))
        manifest.pop("cover")
        manifest.update(version=2, emma_look_id="emma-cream-winter-v1")
        if problem == "look":
            manifest["emma_look_id"] = "unused"
        if problem == "mixed":
            archive.writestr("scene/01.png", original.read("scene/01.png"))
        archive.writestr("episodio.json", json.dumps(manifest))
        archive.writestr("reference/friends.png", original.read("scene/01.png"))
        if problem != "missing":
            archive.writestr("reference/world.png", original.read("scene/02.png"))
    return {"package": ("cartoon.zip", package.getvalue(), "application/zip")}


def test_cartoon_import_preserves_motion_and_requires_cost_confirmation(studio):
    page = studio.post("/episodes/import", files=cartoon_package(), headers=ORIGIN)
    assert page.status_code == 200 and "3/3 completo" in page.text
    url = page.url.path
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        ep = db.get(Episode, url.rsplit("/", 1)[1])
        service = PipelineService(db, main.settings)
        assert not ep.photo_story and not ep.jobs
        assert len(service.reference_images(ep)) == 3
        assert service.selected_emma_look_id(ep) == "emma-cream-winter-v1"
        assert not service.content_is_approved(ep, "lyrics")
        assert not any(a.kind in {AssetKind.PHOTO, AssetKind.VIDEO_SCENE} for a in ep.assets)
        assert ep.actual_cost_usd == 0
        song = ep.lyrics_text
    scene_page = studio.post(url + "/lyrics/approve", headers=ORIGIN, data={
        "lyrics_text": song, "prepare_storyboard": "true",
    })
    assert 'data-current="storyboard-review"' in scene_page.text
    with contextmanager(main.app.dependency_overrides[get_db])() as db:
        ep = db.get(Episode, url.rsplit("/", 1)[1])
        assert ep.storyboard_json[0]["shot"] == "Primo piano"
        assert all("3D animation" in scene["prompt"] for scene in ep.storyboard_json)


@pytest.mark.parametrize("problem", ["missing", "look", "mixed"])
def test_cartoon_import_rejects_ambiguous_or_incomplete_pack(studio, problem):
    response = studio.post("/episodes/import", files=cartoon_package(problem), headers=ORIGIN)
    assert response.status_code == 400
    assert 'class="episode-card"' not in studio.get("/").text


def test_seasonal_arrangement():
    plan = build_music_v2_composition_plan(
        lyrics="[Intro]\nToc toc toc!\n[Finale]\nSuona la festa!",
        duration_seconds=16, bpm=90,
        music_direction="Voce femminile, valzer natalizio in tre quarti. Tre colpi alla porta. Campanello dorato.",
    )
    opening, closing = plan["chunks"]
    assert "gentle waltz in 3/4 time" in opening["positive_styles"]
    assert "open with three soft rhythmic knocks on wood" in opening["positive_styles"]
    assert "a bright handbell answers the final sung three-note call" in closing["positive_styles"]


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
