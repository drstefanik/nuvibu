"""Editable bilingual starters. Each pair of lines has a visual action."""
from dataclasses import dataclass

from ..models import Episode


@dataclass(frozen=True)
class Beat:
    it: str
    en: str
    action: str
    focus: str


SONGS = {
    "la-fattoria-v1": (
        Beat("Toc toc toc, nel fienile, / chi si muove nel cortile?",
             "Knock, knock, knock upon the door! / Who is padding on the floor?",
             "Emma bussa al portone rosso. Due orecchie da gatto spuntano dal fieno.", "fienile"),
        Beat("Miao miao miao, due baffetti, / due zampine sui miei stivaletti!",
             "Meow, meow, whiskers peep, / tiny paws land on my feet!",
             "Emma guarda il gatto che esce dal fieno, miagola e le sfiora i piedi.", "gatto"),
        Beat("Gatto, gatto, come fai? / Miao miao miao, lo sapevo sai!",
             "Little cat, what do you say? / Meow, meow, meow, come out and play!",
             "Emma guarda il gatto, lo indica e alza la mano all’orecchio. Il gatto risponde miagolando.", "gatto"),
        Beat("Cane, cane, vieni qua! / Bau bau bau, eccoti già!",
             "Puppy, puppy, where are you? / Woof, woof, woof, I hear you too!",
             "Emma si gira verso il cane che corre nella sua direzione e si siede scodinzolando.", "cane"),
        Beat("Tra i papaveri laggiù / una mucca canta muu!",
             "By the poppies, red and blue, / hear the cow sing moo, moo, moo!",
             "Emma indica la mucca oltre la staccionata. La mucca alza il muso e muggisce.", "mucca"),
        Beat("Una palla bianca va, / bee, la pecora è già qua!",
             "Something fluffy skips my way. / Baa, the sheep is out to play!",
             "Emma scopre la pecora bianca che saltella accanto alla mucca e bela.", "pecora"),
        Beat("Mucca, mucca, come fai? / Muu muu muu, lo sapevo sai!",
             "Little cow, what do you say? / Moo, moo, moo, come out and play!",
             "Emma apre le braccia al muggito della mucca e poi invita la pecora a rispondere.", "mucca"),
        Beat("Pecorella, tocca a te! / Bee bee bee, canta con me!",
             "Fluffy sheep, now sing with me! / Baa, baa, baa, as loud as can be!",
             "Emma batte tre volte le mani. A ogni battito la pecora fa un breve belato.", "pecora"),
        Beat("Miao e bau, poi muu e bee, / quattro voci insieme a me!",
             "Meow and woof and moo and baa, / four friends singing, here we are!",
             "Emma dirige il coro indicando in ordine gatto, cane, mucca e pecora. Nuvi dondola in alto.", "coro"),
        Beat("Si richiude il portoncino, / miao! Ci saluta il gattino!",
             "Close the door and wave goodbye. / One last meow as we pass by!",
             "Emma saluta, accosta il portone e ride quando il gatto fa capolino dalla fessura.", "gatto"),
    ),
    "nanna-arcobaleno-v1": (
        Beat("Nuvi passa piano piano, / Emma tende la sua mano.",
             "Nuvi drifts across the sky, / Emma waves as dreams float by.",
             "Emma alza la mano. Nuvi scivola lentamente fino alle sue dita nel cielo al tramonto.", "Nuvi"),
        Beat("Sopra un filo di sereno / scende giù l’arcobaleno.",
             "In a ribbon soft and bright, / down the rainbow comes tonight.",
             "Emma sfiora l’arco colorato che scende fino a formare una piccola rampa.", "arcobaleno"),
        Beat("Dormi, stella, dormi un po’, / con la mano ti cullerò.",
             "Sleep, little star, close your eyes. / I will rock you through the skies.",
             "Emma raccoglie una stella luminosa e la dondola fra i palmi senza stringerla.", "stella"),
        Beat("Dondola, dondola, su e giù, / sotto un cielo di velluto blu.",
             "Gently rocking, to and fro, / in the velvet blue we go.",
             "Emma si dondola insieme a Nuvi. I colori del cielo passano gradualmente al blu.", "Nuvi"),
        Beat("Nuvi porta la coperta, / c’è una culla che ti aspetta.",
             "Nuvi brings a blanket near, / rock the cradle, little dear.",
             "Emma e Nuvi aprono una coperta soffice vicino alla culla volante. La luna fa capolino.", "culla"),
        Beat("Con un soffio, senza fretta, / si addormenta la stellina.",
             "One soft breath, a tiny sigh, / sleepy star, your bed is nigh.",
             "Emma soffia sulla stella. La luce diventa tenue mentre Emma la adagia nella culla.", "stella"),
        Beat("Dormi, stella, dormi un po’, / con la mano ti cullerò.",
             "Sleep, little star, close your eyes. / I will rock you through the skies.",
             "Emma dondola la culla con una mano mentre Nuvi si accoccola al suo fianco.", "culla"),
        Beat("Dondola, dondola, su e giù, / sotto un cielo di velluto blu.",
             "Gently rocking, to and fro, / in the velvet blue we go.",
             "Emma guarda la culla rallentare. Il riflesso blu si ferma sulla coperta.", "culla"),
        Beat("Luna, lascia un lumicino / sul mio morbido cuscino.",
             "Moon, please leave a little light / on my pillow through the night.",
             "Emma indica la luna. Una luce calda scivola sul cuscino di nuvole.", "luna"),
        Beat("Nuvi chiude gli occhi e poi / dorme il cielo insieme a noi.",
             "Nuvi closes both eyes too. / Sleepy sky, goodnight to you.",
             "Emma chiude gli occhi appoggiata a Nuvi. La stella resta appena accesa nella culla.", "Nuvi"),
    ),
    "wimbledon-tennis-v1": (
        Beat("Sul prato verde, chi c’è qua? / È Ace che rotola di là!",
             "Rolling through the grass so green, / Ace is bouncing into the scene!",
             "Emma si china e ferma con la racchetta Ace, l’unica pallina gialla sul campo da tennis.", "Ace"),
        Beat("Emma impugna la racchetta, / Ace fa un salto e poi l’aspetta.",
             "Emma lifts her racket high. / Ace jumps up into the sky!",
             "Emma alza la racchetta orizzontale sotto Ace. La pallina cade al centro delle corde.", "racchetta"),
        Beat("Tap tap, Ace, rimbalza su! / Tap tap, Ace, ritorna giù!",
             "Tap, tap, Ace, bounce up high! / Tap, tap, Ace, come down from the sky!",
             "Emma alza la racchetta e guarda Ace che salta due volte sulle corde tese. Mostra entrambi i contatti.", "Ace"),
        Beat("Uno, due, racchetta e via, / vola sopra la rete e vai!",
             "One, two, swing, now off you go! / Over the net, then down below!",
             "Emma colpisce Ace di diritto. La pallina supera la rete e rimbalza sul prato opposto.", "rete"),
        Beat("Un rimbalzo, poi un altro, / Ace ritorna con un salto.",
             "One more bounce upon the ground, / Ace comes hopping back around.",
             "Emma segue con lo sguardo Ace che torna autonomamente sul suo lato della rete con un balzo.", "Ace"),
        Beat("Piede a destra, passo a lato, / che rovescio sul bel prato!",
             "Step aside and turn around, / backhand bounce upon the ground!",
             "Emma gira le spalle di lato ed esegue un rovescio corto. Ace tocca le corde e poi il prato.", "rovescio"),
        Beat("Tap tap, Ace, rimbalza su! / Tap tap, Ace, ritorna giù!",
             "Tap, tap, Ace, bounce up high! / Tap, tap, Ace, come down from the sky!",
             "Emma raccoglie Ace con il piatto della racchetta e ripete i due palleggi a ritmo.", "Ace"),
        Beat("Uno, due, racchetta e via, / vola sopra la rete e vai!",
             "One, two, swing, now off you go! / Over the net, then down below!",
             "Emma lancia in alto Ace e lo colpisce con la racchetta. Il servizio supera la rete.", "servizio"),
        Beat("Ace sorride, salta ancora, / Emma ride e lo rincorre.",
             "Ace rolls back along the line. / Emma grins, just one more time!",
             "Emma corre lungo la linea bianca seguendo Ace, che rotola verso il paletto della rete.", "Ace"),
        Beat("La partita è già finita? / Tap tap, Ace, un’altra sfida!",
             "Is it time to end our game? / Tap, tap, Ace, let's play again!",
             "Emma blocca Ace sulla racchetta, ride e prepara un nuovo palleggio al centro del campo.", "racchetta"),
    ),
}


def starter_script(episode: Episode) -> tuple[str, list[dict]]:
    beats = SONGS[episode.concept_json["starter"]]
    en = episode.language == "en"
    chorus = "Chorus" if en else "Ritornello"
    end = "Outro" if en else "Finale"
    sections = [
        ("Intro", (0, 1)), (chorus, (2, 3)),
        ("Verse 1" if en else "Strofa 1", (4, 5)),
        (chorus, (6, 7)), (end, (8, 9)),
    ]
    if episode.duration_seconds <= 30:
        sections = [(chorus, (2, 3)), (end, (9,))]
    elif episode.duration_seconds <= 55:
        sections.pop(3)
    elif episode.duration_seconds > 100:
        sections.insert(-1, sections[1])
    text, plan = [], []
    for label, indices in sections:
        text.append(f"[{label}]")
        for index in indices:
            beat = beats[index]
            cue, line = (beat.en if en else beat.it).split(" / ")
            text.extend([cue, line])
            plan.append({"lyric_cue": cue, "word": beat.focus, "action": beat.action})
        text.append("")
    return "\n".join(text).strip(), plan
