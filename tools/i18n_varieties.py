"""French, German and Italian for the sentences that gen_varieties.py builds from facts.

translate() takes such an English text apart again: into sentences, or into the parts of the
short line in the list. It returns None for a text it does not know completely.
"""

from __future__ import annotations

from collections.abc import Callable
import re

Words = tuple[str, str, str]  # French, German, Italian

COLOURS: dict[str, Words] = {
    "dark red": ("rouge foncé", "dunkelrot", "rosso scuro"), "red": ("rouge", "rot", "rosso"), "orange-red": ("rouge orangé", "orangerot", "rosso arancio"),
    "red-brown": ("brun-rouge", "rotbraun", "rosso-marrone"), "purple-red": ("rouge violacé", "purpurrot", "rosso porpora"), "brown": ("brun", "braun", "marrone"),
    "golden yellow": ("jaune d'or", "goldgelb", "giallo oro"), "yellow": ("jaune", "gelb", "giallo"), "light yellow": ("jaune clair", "hellgelb", "giallo chiaro"),
    "yellow-green": ("vert-jaune", "gelbgrün", "giallo-verde"), "orange-yellow": ("jaune orangé", "orangegelb", "giallo arancio"), "orange": ("orange", "orange", "arancione"),
    "dark purple": ("violet foncé", "dunkelviolett", "viola scuro"), "purple": ("violet", "violett", "viola"), "light green": ("vert clair", "hellgrün", "verde chiaro"),
    "dark green": ("vert foncé", "dunkelgrün", "verde scuro"), "blue-green": ("bleu-vert", "blaugrün", "verde-azzurro"), "blue-grey": ("gris-bleu", "blaugrau", "grigio-azzurro"),
    "cream": ("crème", "cremefarben", "crema"), "salmon": ("rose saumon", "lachsfarben", "salmone"), "black": ("noir", "schwarz", "nero"), "white": ("blanc", "weiß", "bianco"),
    "pink": ("rose", "rosa", "rosa"), "green": ("vert", "grün", "verde"), "blue": ("bleu", "blau", "blu"), "grey": ("gris", "grau", "grigio"),
}
TASTES: dict[str, Words] = {
    "sweet": ("sucré", "süß", "dolce"), "tangy": ("acidulé", "säuerlich-frisch", "acidulo"), "fruity": ("fruité", "fruchtig", "fruttato"), "aromatic": ("aromatique", "aromatisch", "aromatico"),
    "nutty": ("de noisette", "nussig", "di nocciola"), "mild": ("doux", "mild", "delicato"), "spicy": ("épicé", "würzig", "speziato"), "peppery": ("poivré", "pfeffrig", "pepato"),
    "juicy": ("juteux", "saftig", "succoso"), "slightly bitter": ("légèrement amer", "leicht bitter", "leggermente amaro"), "creamy": ("crémeux", "cremig", "cremoso"),
    "citrusy": ("citronné", "zitronig", "agrumato"), "smoky": ("fumé", "rauchig", "affumicato"),
}
USES: dict[str, Words] = {
    "for sauce": ("pour les sauces", "für Soße", "per le salse"), "for drying": ("pour le séchage", "zum Trocknen", "da essiccare"),
    "for pickling": ("pour les conserves", "zum Einlegen", "per i sottaceti"), "for stuffing": ("à farcir", "zum Füllen", "da farcire"),
    "raw or in salads": ("cru ou en salade", "roh oder im Salat", "a crudo o in insalata"), "for soup": ("pour la soupe", "für Suppe", "per le zuppe"), "for frying": ("à poêler", "zum Braten", "in padella"),
    "for grilling": ("pour le gril", "zum Grillen", "alla griglia"), "for mash": ("pour la purée", "für Püree", "per il purè"), "for juice": ("pour le jus", "für Saft", "per i succhi"),
    "for jam": ("pour la confiture", "für Marmelade", "per le marmellate"), "for wine": ("pour le vin", "für Wein", "per il vino"), "for freezing": ("pour la congélation", "zum Einfrieren", "da congelare"),
    "for carving": ("à creuser et à décorer", "zum Aushöhlen", "da intagliare"),
}
LANDS: dict[str, Words] = {  # as they stand before or after "variety"
    "Russian": ("russe", "russische", "russa"), "Ukrainian": ("ukrainienne", "ukrainische", "ucraina"), "Italian": ("italienne", "italienische", "italiana"),
    "French": ("française", "französische", "francese"), "Spanish": ("espagnole", "spanische", "spagnola"), "Portuguese": ("portugaise", "portugiesische", "portoghese"),
    "German": ("allemande", "deutsche", "tedesca"), "Dutch": ("néerlandaise", "niederländische", "olandese"), "Belgian": ("belge", "belgische", "belga"),
    "British": ("britannique", "britische", "britannica"), "American": ("américaine", "amerikanische", "americana"), "Mexican": ("mexicaine", "mexikanische", "messicana"),
    "Peruvian": ("péruvienne", "peruanische", "peruviana"), "Brazilian": ("brésilienne", "brasilianische", "brasiliana"), "Japanese": ("japonaise", "japanische", "giapponese"),
    "Chinese": ("chinoise", "chinesische", "cinese"), "Hungarian": ("hongroise", "ungarische", "ungherese"), "Bulgarian": ("bulgare", "bulgarische", "bulgara"),
    "Turkish": ("turque", "türkische", "turca"), "Greek": ("grecque", "griechische", "greca"), "Polish": ("polonaise", "polnische", "polacca"), "Czech": ("tchèque", "tschechische", "ceca"),
    "Indian": ("indienne", "indische", "indiana"), "Thai": ("thaïlandaise", "thailändische", "thailandese"), "Korean": ("coréenne", "koreanische", "coreana"),
    "Austrian": ("autrichienne", "österreichische", "austriaca"), "Swiss": ("suisse", "Schweizer", "svizzera"), "Danish": ("danoise", "dänische", "danese"),
    "Swedish": ("suédoise", "schwedische", "svedese"), "Norwegian": ("norvégienne", "norwegische", "norvegese"), "Finnish": ("finlandaise", "finnische", "finlandese"),
    "Croatian": ("croate", "kroatische", "croata"), "Romanian": ("roumaine", "rumänische", "rumena"), "Georgian": ("géorgienne", "georgische", "georgiana"),
    "Jamaican": ("jamaïcaine", "jamaikanische", "giamaicana"), "Trinidadian": ("de Trinité", "trinidadische", "di Trinidad"), "Surinamese": ("surinamaise", "surinamische", "surinamese"),
    "Bolivian": ("bolivienne", "bolivianische", "boliviana"), "Chilean": ("chilienne", "chilenische", "cilena"), "Canadian": ("canadienne", "kanadische", "canadese"),
    "Australian": ("australienne", "australische", "australiana"), "South African": ("sud-africaine", "südafrikanische", "sudafricana"), "Estonian": ("estonienne", "estnische", "estone"),
    "Latvian": ("lettone", "lettische", "lettone"), "Lithuanian": ("lituanienne", "litauische", "lituana"), "Armenian": ("arménienne", "armenische", "armena"),
    "Iranian": ("iranienne", "iranische", "iraniana"), "Syrian": ("syrienne", "syrische", "siriana"), "Egyptian": ("égyptienne", "ägyptische", "egiziana"),
    "Cuban": ("cubaine", "kubanische", "cubana"), "Ecuadorian": ("équatorienne", "ecuadorianische", "ecuadoriana"), "Colombian": ("colombienne", "kolumbianische", "colombiana"),
    "Slovenian": ("slovène", "slowenische", "slovena"), "Serbian": ("serbe", "serbische", "serba"),
}
SCENTS: dict[str, Words] = {
    "mandarin": ("la mandarine", "Mandarine", "mandarino"), "melon": ("le melon", "Melone", "melone"), "lemon": ("le citron", "Zitrone", "limone"), "banana": ("la banane", "Banane", "banana"),
    "strawberry": ("la fraise", "Erdbeere", "fragola"), "pineapple": ("l'ananas", "Ananas", "ananas"), "apple and lemon": ("la pomme et le citron", "Apfel und Zitrone", "mela e limone"),
    "basil": ("le basilic", "Basilikum", "basilico"), "berries": ("les baies", "Beeren", "frutti di bosco"), "lime": ("le citron vert", "Limette", "lime"), "ginger": ("le gingembre", "Ingwer", "zenzero"),
    "hazelnut": ("la noisette", "Haselnuss", "nocciola"), "rose": ("la rose", "Rose", "rosa"), "orange": ("l'orange", "Orange", "arancia"), "carrot": ("la carotte", "Möhre", "carota"),
}
PARTS: dict[str, Words] = {
    "leaves": ("Feuilles", "Blätter", "Foglie"), "heads": ("Têtes", "Köpfe", "Teste"), "tubers": ("Tubercules", "Knollen", "Tuberi"), "roots": ("Racines", "Wurzeln", "Radici"),
    "radishes": ("Radis", "Radieschen", "Ravanelli"), "bulbs": ("Bulbes", "Zwiebeln", "Bulbi"), "pods": ("Cosses", "Hülsen", "Baccelli"), "beans": ("Haricots", "Bohnen", "Fagioli"),
    "seeds": ("Graines", "Samen", "Semi"), "stalks": ("Tiges", "Stangen", "Coste"), "cobs": ("Épis", "Kolben", "Pannocchie"), "berries": ("Baies", "Beeren", "Bacche"),
    "grapes": ("Raisins", "Trauben", "Acini"), "nuts": ("Noix", "Nüsse", "Noci"), "blackberries": ("Mûres", "Brombeeren", "More"), "raspberries": ("Framboises", "Himbeeren", "Lamponi"),
    "sprouts": ("Choux", "Röschen", "Cavolini"), "florets": ("Bouquets", "Röschen", "Cimette"), "hop cones": ("Cônes de houblon", "Hopfendolden", "Coni di luppolo"),
    "flower buds": ("Boutons floraux", "Blütenknospen", "Boccioli"), "strawberries": ("Fraises", "Erdbeeren", "Fragole"), "fruits": ("Fruits", "Früchte", "Frutti"),
}
HEATS: dict[str, Words] = {
    "mild": ("doux", "mild", "delicato"), "medium hot": ("moyennement piquant", "mittelscharf", "mediamente piccante"), "hot": ("piquant", "scharf", "piccante"),
    "extremely hot": ("extrêmement piquant", "extrem scharf", "estremamente piccante"),
}
# The same after "piccantezza", which is feminine.
ITALIAN_HEATS = {"mild": "lieve", "medium hot": "media", "hot": "forte", "extremely hot": "estrema"}
RESIST: dict[str, Words] = {
    "late blight": ("au mildiou", "Kraut- und Braunfäule", "alla peronospora"), "mildew": ("à l'oïdium", "Mehltau", "all'oidio"), "bolting": ("à la montée en graines", "Schossen", "alla salita a seme"),
}
GOOD: dict[str, Words] = {
    "crops heavily": ("produit beaucoup", "trägt reich", "produce molto"), "stores well": ("se conserve bien", "ist lange haltbar", "si conserva bene"),
    "copes well with cold": ("supporte bien le froid", "verträgt Kälte gut", "sopporta bene il freddo"),
}
TYPES: dict[str, Words] = {
    "cherry tomato": ("tomate cerise", "Kirschtomate", "pomodoro ciliegino"), "small round tomato": ("petite tomate ronde", "kleine runde Tomate", "pomodoro tondo piccolo"),
    "medium-sized tomato": ("tomate moyenne", "mittelgroße Tomate", "pomodoro medio"), "beefsteak tomato": ("tomate charnue", "Fleischtomate", "pomodoro carnoso"),
    "plum tomato": ("tomate allongée", "Eiertomate", "pomodoro allungato"), "small elongated tomato": ("petite tomate allongée", "kleine längliche Tomate", "pomodorino allungato"),
    "stuffing tomato": ("tomate à farcir", "Tomate zum Füllen", "pomodoro da farcire"), "wild tomato": ("tomate sauvage", "Wildtomate", "pomodoro selvatico"),
    "summer strawberry": ("fraise non remontante", "einmal tragende Erdbeere", "fragola unifera"), "everbearing strawberry": ("fraise remontante", "mehrmals tragende Erdbeere", "fragola rifiorente"),
    "strawberry": ("fraise", "Erdbeere", "fragola"), "pale pineberry": ("fraise ananas pâle", "helle Ananaserdbeere", "fragola ananas chiara"),
    "outdoor grape": ("raisin de plein air", "Freilandtraube", "uva da pieno campo"), "greenhouse grape": ("raisin de serre", "Traube fürs Gewächshaus", "uva da serra"),
    "seedless grape": ("raisin sans pépins", "kernlose Traube", "uva senza semi"), "bush bean": ("haricot nain", "Buschbohne", "fagiolino nano"), "pole bean": ("haricot à rames", "Stangenbohne", "fagiolino rampicante"),
    "bush flat bean": ("haricot plat nain", "flache Buschbohne", "fagiolo piatto nano"), "pole flat bean": ("haricot plat à rames", "flache Stangenbohne", "fagiolo piatto rampicante"),
    "pole romano bean": ("haricot coco plat à rames", "breite Stangenbohne", "fagiolo romano rampicante"), "fine bush bean (haricot vert)": ("haricot vert fin nain", "feine Buschbohne", "fagiolino fine nano"),
    "bush dry bean": ("haricot sec nain", "niedrige Trockenbohne", "fagiolo da granella nano"), "climbing dry bean": ("haricot sec grimpant", "kletternde Trockenbohne", "fagiolo da granella rampicante"),
    "dwarf runner bean": ("haricot d'Espagne nain", "niedrige Feuerbohne", "fagiolo di Spagna nano"), "climbing runner bean": ("haricot d'Espagne grimpant", "kletternde Feuerbohne", "fagiolo di Spagna rampicante"),
    "dwarf pea": ("petit pois nain", "niedrige Erbse", "pisello nano"), "tall climbing pea": ("petit pois à rames", "hohe Reisererbse", "pisello rampicante alto"),
    "hardneck garlic": ("ail à tige florale", "Hartneck-Knoblauch", "aglio a collo duro"), "summer carrot": ("carotte d'été", "Sommermöhre", "carota estiva"), "winter carrot": ("carotte d'hiver", "Wintermöhre", "carota invernale"),
    "autumn raspberry": ("framboise d'automne", "Herbsthimbeere", "lampone autunnale"), "summer raspberry": ("framboise d'été", "Sommerhimbeere", "lampone estivo"),
    "thornless blackberry": ("mûre sans épines", "dornenlose Brombeere", "mora senza spine"), "cantaloupe melon": ("melon cantaloup", "Cantaloupe-Melone", "melone cantalupo"),
    "winter melon": ("melon d'hiver", "Wintermelone", "melone invernale"), "snack cucumber": ("mini-concombre", "Snackgurke", "cetriolo snack"), "round radish": ("radis rond", "rundes Radieschen", "ravanello tondo"),
    "long radish": ("radis long", "längliches Radieschen", "ravanello lungo"), "loose-leaf lettuce": ("laitue à couper", "Pflücksalat", "lattuga da taglio"), "curly lettuce": ("laitue frisée", "Krauser Salat", "lattuga riccia"),
    "salad leaf mix": ("mélange de jeunes salades", "Blattsalatmischung", "misticanza"), "adjuma type": ("type adjuma", "Adjuma-Typ", "tipo adjuma"),
    "overwintering onion": ("oignon à hiverner", "Winterzwiebel", "cipolla svernante"), "large onion": ("gros oignon", "große Zwiebel", "cipolla grossa"),
    "winter cauliflower": ("chou-fleur d'hiver", "Winterblumenkohl", "cavolfiore invernale"), "autumn cauliflower": ("chou-fleur d'automne", "Herbstblumenkohl", "cavolfiore autunnale"),
    "hull-less seed pumpkin": ("courge à graines nues", "Kürbis mit schalenlosen Kernen", "zucca da semi senza guscio"), "flat leaf": ("feuille plate", "glattes Blatt", "foglia liscia"),
    "tomato-shaped pepper": ("poivron-tomate", "Tomatenpaprika", "peperone a pomodoro"), "round beet": ("betterave ronde", "runde Bete", "barbabietola tonda"), "long beet": ("betterave longue", "lange Bete", "barbabietola lunga"),
    "climbing": ("grimpant", "kletternd", "rampicante"), "dwarf": ("nain", "niedrig", "a crescita bassa"), "mini type": ("type mini", "Mini-Typ", "tipo mini"), "dwarf tree": ("arbre nain", "Zwergbaum", "albero nano"),
    "waxy": ("chair ferme", "festkochend", "soda"), "all-round": ("chair assez ferme", "vorwiegend festkochend", "versatile"), "floury": ("farineuse", "mehlig", "farinosa"),
    "very early": ("très précoce", "sehr früh", "molto precoce"), "early": ("précoce", "früh", "precoce"), "mid-season": ("demi-précoce", "mittelfrüh", "medio-precoce"), "second early": ("demi-précoce", "mittelfrüh", "medio-precoce"),
    "maincrop": ("tardive", "spät", "tardiva"), "late": ("tardive", "spät", "tardiva"), "early variety": ("variété précoce", "frühe Sorte", "varietà precoce"),
    "mid-season variety": ("variété demi-précoce", "mittelfrühe Sorte", "varietà medio-precoce"), "late variety": ("variété tardive", "späte Sorte", "varietà tardiva"),
    "female plant": ("plante femelle", "weibliche Pflanze", "pianta femmina"), "male plant": ("plante mâle", "männliche Pflanze", "pianta maschio"), "self-fertile": ("autofertile", "selbstfruchtbar", "autofertile"),
}
FIXED: dict[str, Words] = {
    "This plant bears no fruit itself, but pollinates the female plants nearby.":
        ("Cette plante ne donne pas de fruits, mais pollinise les plantes femelles proches.",
         "Diese Pflanze trägt selbst keine Früchte, bestäubt aber die weiblichen Pflanzen in der Nähe.", "Questa pianta non fa frutti, ma impollina le piante femmina vicine."),
    "Plant a male nearby, otherwise there will be no fruit.":
        ("Plantez un pied mâle à proximité, sinon il n'y aura pas de fruits.", "Pflanze eine männliche Pflanze in die Nähe, sonst gibt es keine Früchte.", "Pianta vicino un maschio, altrimenti non ci saranno frutti."),
    "One plant is enough for fruit.": ("Une seule plante suffit pour avoir des fruits.", "Eine Pflanze genügt für Früchte.", "Per avere frutti basta una pianta."),
    "The plant climbs: give it canes, pea sticks or a net.":
        ("La plante grimpe : donnez-lui des tuteurs, des branchages ou un filet.", "Die Pflanze klettert: gib ihr Stangen, Reiser oder ein Netz.", "La pianta si arrampica: dalle canne, frasche o una rete."),
    "The plant stays low and needs no tall canes.": ("La plante reste basse et n'a pas besoin de hauts tuteurs.", "Die Pflanze bleibt niedrig und braucht keine hohen Stangen.", "La pianta resta bassa e non ha bisogno di tutori alti."),
    "The plant hardly trails, handy in a smaller garden.":
        ("La plante court très peu, pratique dans un petit jardin.", "Die Pflanze rankt kaum, praktisch in einem kleineren Garten.", "La pianta si allarga poco, comoda in un orto piccolo."),
    "It crops early.": ("La récolte est précoce.", "Die Ernte beginnt früh.", "Il raccolto è precoce."),
    "It crops fairly late.": ("La récolte est assez tardive.", "Die Ernte kommt ziemlich spät.", "Il raccolto è piuttosto tardivo."),
    "It prefers a greenhouse or tunnel.": ("Cette variété préfère une serre ou un tunnel.", "Diese Sorte wächst am liebsten im Gewächshaus oder Tunnel.", "Preferisce una serra o un tunnel."),
    "It also does well outdoors in open ground.": ("Elle réussit aussi dehors, en pleine terre.", "Auch draußen im Freiland gedeiht sie gut.", "Cresce bene anche all'aperto, in piena terra."),
    "Suitable for a roomy pot.": ("Convient à un grand pot.", "Geeignet für einen großen Topf.", "Adatta a un vaso grande."),
    "Pretty to look at as well.": ("Jolie à regarder aussi.", "Auch hübsch anzusehen.", "È anche bella da vedere."),
    "F1 hybrid: buy new seed every year, as saved seed gives different plants.":
        ("Hybride F1 : achetez de nouvelles graines chaque année, car vos propres graines donnent des plantes différentes.",
         "F1-Hybride: Kaufe jedes Jahr neues Saatgut, denn eigenes Saatgut ergibt andere Pflanzen.", "Ibrido F1: compra semi nuovi ogni anno, perché quelli raccolti da te danno piante diverse."),
    "Easy, even if you are just starting out.": ("Facile, même si vous débutez.", "Einfach, auch wenn du gerade erst anfängst.", "Facile, anche se cominci ora."),
    "Needs a bit more experience.": ("Demande un peu plus d'expérience.", "Braucht etwas mehr Erfahrung.", "Richiede un po' più di esperienza."),
    "We have no special features for this variety yet.":
        ("Nous n'avons pas encore de particularités pour cette variété.", "Zu dieser Sorte haben wir noch keine Besonderheiten.", "Per questa varietà non abbiamo ancora caratteristiche particolari."),
    "The growing info below applies to it too.": ("Les conseils de culture ci-dessous valent aussi pour elle.", "Die Anbautipps unten gelten auch für sie.", "I consigli di coltivazione qui sotto valgono anche per lei."),
}


def listed(text: str, table: dict[str, Words]) -> Words | None:
    """Translate a list such as "red, yellow and dark green" word for word."""
    if text in table:
        return table[text]
    items = re.split(r", | and ", text)
    if not all(item in table for item in items):
        return None
    return tuple(
        f"{', '.join(words[:-1])} {word} {words[-1]}"
        for word, words in zip(("et", "und", "e"), zip(*(table[item] for item in items), strict=True), strict=True)
    )


def measure(text: str) -> Words | None:
    """Translate "about 1.5 kg", "10 to 12 cm" or "about 1,000"."""
    if not (match := re.fullmatch(r"(about )?([\d.,]+)(?: to ([\d.,]+))?( \w+)?", text)):
        return None
    about, low, high, unit = match.groups()
    french, german, italian = (
        [value.translate(marks) for value in (low, high) if value]
        for marks in (str.maketrans({",": "\u202f", ".": ","}), str.maketrans(",.", ".,"), str.maketrans(",.", ".,"))
    )
    return (
        ("environ " if about else "") + " à ".join(french) + (unit or ""),
        ("etwa " if about else "") + " bis ".join(german) + (unit or ""),
        ("circa " if about else "") + "-".join(italian) + (unit or ""),
    )


def looks(part: str, rest: str) -> Words | None:
    """Translate "are red, weigh 300 to 500 g and grow 10 to 12 cm long"."""
    if part not in PARTS:
        return None
    french, german, italian = [], [], []
    pattern = r"(are|weigh|grow) (.+?)(?=(?:, | and )(?:are|weigh|grow) |$)"
    if re.sub(pattern, "", rest).replace(" and ", "").replace(", ", ""):
        return None
    for verb, value in re.findall(pattern, rest):
        end = ("", "", "")
        if verb == "grow":
            value, _, direction = value.rpartition(" ")
            end = {"long": (" de long", " lang", " di lunghezza"), "across": (" de diamètre", " breit", " di diametro")}[direction]
        if (found := listed(value, COLOURS) if verb == "are" else measure(value)) is None:
            return None
        french.append({"are": "couleur ", "weigh": "", "grow": ""}[verb] + found[0] + end[0])
        german.append({"are": "sind ", "weigh": "wiegen ", "grow": "werden "}[verb] + found[1] + end[1])
        italian.append({"are": "colore ", "weigh": "", "grow": ""}[verb] + found[2] + end[2])
    joined = german[0] if len(german) == 1 else f"{', '.join(german[:-1])} und {german[-1]}"
    return f"{PARTS[part][0]} : {', '.join(french)}.", f"Die {PARTS[part][1]} {joined}.", f"{PARTS[part][2]}: {', '.join(italian)}."


def tubers(text: str) -> Words | None:
    """Translate "red skin and yellow flesh"."""
    french, german, italian = [], [], []
    for bit in text.split(" and "):
        colour, _, part = bit.rpartition(" ")
        if colour not in COLOURS or part not in ("skin", "flesh"):
            return None
        french.append(f"{'peau' if part == 'skin' else 'chair'} {feminine(COLOURS[colour][0])}")
        german.append(f"{'Schale' if part == 'skin' else 'Fleisch'} {COLOURS[colour][1]}")
        italian.append(f"{'buccia' if part == 'skin' else 'pasta'} {feminine(COLOURS[colour][2])}")
    return f"Tubercules : {', '.join(french)}.", f"Knollen: {', '.join(german)}.", f"Tuberi: {', '.join(italian)}."


def feminine(colour: str) -> str:
    """Return a single French or Italian colour as it stands after "peau", "chair", "buccia" or "pasta"."""
    return {"blanc": "blanche", "violet": "violette", "brun": "brune", "vert": "verte", "bleu": "bleue", "noir": "noire",
            "bianco": "bianca", "rosso": "rossa", "giallo": "gialla", "nero": "nera", "grigio": "grigia"}.get(colour, colour)


def _land(match: re.Match[str]) -> Words | None:
    old, land, year, since = match["old"], (match["land"] or "").strip(), match["year"], match["since"]
    if land and land not in LANDS:
        return None
    french, german, italian = LANDS[land] if land else ("", "", "")
    return (
        " ".join(filter(None, ["Une", "ancienne" if old else "", "variété", french])) + (f" de {year}" if year else "") + (f", connue depuis {since}" if since else "") + ".",
        " ".join(filter(None, ["Eine", "alte" if old else "", german, "Sorte"])) + (f" von {year}" if year else "") + (f", bekannt seit {since}" if since else "") + ".",
        ("Un'antica varietà" if old else "Una varietà") + (f" {italian}" if italian else "") + (f" del {year}" if year else "")
        + (f", nota dal {since}" if since else "") + ".",
    )


def _heat(match: re.Match[str]) -> Words | None:
    if match["level"] not in HEATS:
        return None
    french, german, _ = HEATS[match["level"]]
    scale = measure(match["shu"]) if match["shu"] else None
    return (
        f"Force : {french}{f' ({scale[0]} Scoville)' if scale else ''}.",
        f"Schärfe: {german}{f' ({scale[1]} Scoville)' if scale else ''}.",
        f"Piccantezza: {ITALIAN_HEATS[match['level']]}{f' ({scale[2]} Scoville)' if scale else ''}.",
    )


def _good(match: re.Match[str]) -> Words | None:
    if (found := listed(match["what"], GOOD)) is None:
        return None
    who = match["who"]
    french, german, italian = {
        "This variety": ("Cette variété", "Diese Sorte", "Questa varietà"), "The variety": ("La variété", "Die Sorte", "La varietà"),
    }.get(who, (who, who, who))
    return f"{french} {found[0]}.", f"{german} {found[1]}.", f"{italian} {found[2]}."


def _from(table: dict[str, Words], french: str, german: str, italian: str) -> Callable[[re.Match[str]], Words | None]:
    """Return a translator for a sentence with one list in it."""

    def translate_list(match: re.Match[str]) -> Words | None:
        found = listed(match["what"], table)
        return (french.format(found[0]), german.format(found[1]), italian.format(found[2])) if found else None

    return translate_list


SENTENCES: list[tuple[str, Callable[[re.Match[str]], Words | None]]] = [
    (r"An? (?P<old>old )?(?P<land>[A-Z][A-Za-z ]+ )?variety(?: from (?P<year>\d+))?(?:, known since (?P<since>\d+))?\.", _land),
    (r"The tubers have (?P<what>.+)\.", lambda m: tubers(m["what"])),
    (r"The (?P<part>[a-z ]+?) (?P<rest>(?:are|weigh|grow) .+)\.", lambda m: looks(m["part"], m["rest"])),
    (r"Heat: (?P<level>[a-z ]+?)(?: \((?P<shu>.+) Scoville\))?\.", _heat),
    (r"The flavour is (?P<what>.+)\.", _from(TASTES, "Goût : {}.", "Der Geschmack ist {}.", "Sapore: {}.")),
    (r"Rub the leaves and you smell (?P<what>.+)\.", _from(SCENTS, "Froissez les feuilles : elles sentent {}.", "Reibe an den Blättern: Sie duften nach {}.", "Strofina le foglie: profumano di {}.")),
    (r"(?P<who>This variety|The variety|'.+') (?P<what>(?:crops|stores|copes) .+)\.", _good),
    (r"It has good resistance to (?P<what>.+)\.", _from(RESIST, "Elle résiste bien {}.", "Sie ist widerstandsfähig gegen {}.", "Resiste bene {}.")),
    (r"Especially good (?P<what>.+)\.", _from(USES, "Usage : {}.", "Besonders gut {}.", "Ideale {}.")),
]


def sentence(text: str) -> Words | None:
    """Translate one sentence about a variety."""
    if text in FIXED:
        return FIXED[text]
    for pattern, form in SENTENCES:
        if match := re.fullmatch(pattern, text):
            return form(match)
    return None


def type_part(text: str) -> Words | None:
    """Translate one part of the short line, e.g. "red and yellow" or "300 to 500 g"."""
    if found := TYPES.get(text) or HEATS.get(text) or measure(text) or listed(text, COLOURS) or listed(text, TASTES):
        return found
    first, _, last = text.rpartition(" ")
    if last == "scent" and first in SCENTS:
        return f"sent {SCENTS[first][0]}", f"Duft nach {SCENTS[first][1]}", f"profumo di {SCENTS[first][2]}"
    if last == "variety" and first in LANDS:
        return f"variété {LANDS[first][0]}", f"{LANDS[first][1]} Sorte", f"varietà {LANDS[first][2]}"
    if last in ("skin", "flesh") and first in COLOURS:
        return (f"{'peau' if last == 'skin' else 'chair'} {feminine(COLOURS[first][0])}", f"{'Schale' if last == 'skin' else 'Fleisch'} {COLOURS[first][1]}",
                f"{'buccia' if last == 'skin' else 'pasta'} {feminine(COLOURS[first][2])}")
    return None


def _all(parts: list[str], form: Callable[[str], Words | None], glue: str) -> Words | None:
    found = [form(part) for part in parts]
    return tuple(glue.join(words) for words in zip(*found, strict=True)) if all(found) else None  # type: ignore[arg-type]


def translate(text: str) -> Words | None:
    """Return the French, German and Italian of a text about a variety, or None."""
    if text.endswith("."):
        plain = text.removesuffix(".")
        if taste := listed(plain[:1].lower() + plain[1:], TASTES):
            return tuple(value[:1].upper() + value[1:] + "." for value in taste)  # type: ignore[return-value]
        return _all(re.split(r"(?<=\.) (?=[A-Z'])", text), sentence, " ")
    return _all(re.split(r"[,;] ", text), type_part, ", ")
