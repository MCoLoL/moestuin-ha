"""Generate data/pests.json: common garden pests and diseases, how to prevent and treat them (NL/EN).

Written for this project from general organic-gardening practice in the Netherlands and Belgium.
The months are for the temperate zone; climate.pest_months() moves them for other climates.
Sources for the months of the flies and moths: RHS pest profiles and HOGENT (cabbage root fly).

A helper is a plant to grow next to the crop. Its proof is "tested" when a field or greenhouse
trial found an effect, and "tradition" when gardeners do it but the effect is not proven:
- French marigolds and whitefly: Conboy et al. 2019, PLOS ONE (only when planted from the start)
- French marigolds and root nematodes: WUR/PPO trials with Tagetes patula, not T. erecta
- onions and carrot fly: Uvah & Coaker 1984 (only while the onions are young)
- clover and cabbage root fly: Finch & Collier; they found that a strong smell adds nothing
- sweet alyssum and aphids: USDA-ARS and UC trials in lettuce
Pests of the southern hemisphere: Agriculture Victoria (fruit fly) and Farmer's Weekly South Africa
(bollworm, cutworm, potato ladybird).
Run: python tools/gen_pests.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "custom_components" / "moestuin" / "data" / "pests.json"

CABBAGES = ["kale", "brussels_sprouts", "broccoli", "cauliflower", "cabbage", "red_cabbage", "savoy_cabbage",
            "kohlrabi", "chinese_cabbage", "pointed_cabbage", "romanesco", "cavolo_nero", "pak_choi", "mizuna",
            "radish", "daikon", "turnip", "turnip_greens", "rocket", "swede", "tatsoi", "komatsuna", "choy_sum", "kailan",
            "sprouting_broccoli", "broccolini", "kalettes", "black_radish"]
ONIONS = ["onion", "onion_seed", "red_onion", "shallot", "spring_onion", "garlic", "leek"]
LETTUCES = ["lettuce", "iceberg_lettuce", "romaine", "butterhead", "oak_leaf", "batavia"]
SQUASHES = ["courgette", "round_courgette", "pattypan", "pumpkin", "butternut", "hokkaido", "spaghetti_squash"]
FRUITS = ["tomato", "bell_pepper", "chili_pepper", "eggplant"]
BEANS = ["green_bean", "runner_bean", "broad_bean"]

# id, kind, emoji, months, crops, nl name, en name, nl symptoms, en symptoms, nl remedies, en remedies
PESTS = [
    ("aphids", "pest", "🐜", [4, 5, 6, 7, 8, 9], ["*"], "Bladluis", "Aphids",
     "Kleine groene of zwarte luisjes op jonge scheuten en onder bladeren; krullende, plakkerige bladeren.",
     "Small green or black insects on young shoots and under leaves; curled, sticky leaves.",
     ["Spuit ze weg met een harde waterstraal.", "Laat lieveheersbeestjes, gaasvliegen en vogels hun werk doen.",
      "Spuit bij veel luis met een oplossing van groene zeep (1 eetlepel per liter water)."],
     ["Hose them off with a strong jet of water.", "Let ladybirds, lacewings and birds do their work.",
      "For many aphids, spray with soft soap solution (1 tablespoon per litre of water)."]),
    ("cabbage_white", "pest", "🦋", [5, 6, 7, 8, 9], CABBAGES, "Koolwitje (rupsen)", "Cabbage white caterpillars",
     "Gele eitjes onder het blad en groene of geelzwarte rupsen; grote gaten in de bladeren.",
     "Yellow eggs under leaves and green or yellow-black caterpillars; big holes in the leaves.",
     ["Controleer de bladeren wekelijks en veeg eitjes weg.", "Raap de rupsen met de hand."],
     ["Check the leaves weekly and wipe off eggs.", "Pick the caterpillars by hand."]),
    ("slugs", "pest", "🐌", [3, 4, 5, 6, 7, 8, 9, 10], [*LETTUCES, *SQUASHES, "endive", "frisee", "spinach", "cucumber",
     "strawberry", "pak_choi", "pointed_cabbage", "runner_bean", "kale", "cabbage", "basil", "lambs_lettuce", "swiss_chard", "chinese_cabbage", "green_bean"],
     "Slakken", "Slugs and snails",
     "Weggevreten jonge plantjes en gaten in bladeren, met slijmsporen; vooral na regen en 's nachts.",
     "Young plants eaten and holes in leaves, with slime trails; mostly after rain and at night.",
     ["Raap ze 's avonds met een zaklamp.", "Leg een plank neer en haal er 's ochtends de slakken onder vandaan.",
      "Geef 's ochtends water in plaats van 's avonds.", "Gebruik een slakkenrand of bierval."],
     ["Pick them in the evening with a torch.", "Lay down a board and collect the slugs under it in the morning.",
      "Water in the morning instead of the evening.", "Use a slug collar or a beer trap."]),
    ("carrot_fly", "pest", "🪰", [5, 6, 7, 8, 9], ["carrot", "parsnip", "celeriac", "celery", "parsley", "hamburg_parsley"],
     "Wortelvlieg", "Carrot fly",
     "Bruine gangetjes in de wortels; het loof kleurt roodachtig en verwelkt.",
     "Brown tunnels in the roots; the leaves turn reddish and wilt.",
     ["Oogst aangetaste wortels meteen en laat ze niet in de grond zitten."],
     ["Harvest affected roots at once and do not leave them in the ground."]),
    ("onion_fly", "pest", "🪰", [5, 6, 7, 8], ONIONS, "Uienvlieg", "Onion fly",
     "Jonge uien verwelken en vallen om; witte maden in de bol.",
     "Young onions wilt and fall over; white maggots in the bulb.",
     ["Trek aangetaste planten uit en gooi ze niet op de composthoop."],
     ["Pull up affected plants and do not compost them."]),
    ("leek_moth", "pest", "🦋", [4, 5, 6, 7, 8, 9, 10], ONIONS, "Preimot", "Leek moth",
     "Witte streepjes en gaatjes in de bladeren; kleine rupsjes in het hart van de plant.",
     "White streaks and holes in the leaves; small caterpillars in the heart of the plant.",
     ["Knijp rupsjes en de witte, netvormige cocons op het blad fijn.", "Knip zwaar aangetaste prei kort af, hij groeit weer uit."],
     ["Squash caterpillars and the white, net-like cocoons on the leaves.", "Cut badly affected leeks back, they grow again."]),
    ("allium_leaf_miner", "pest", "🪰", [3, 4, 5, 9, 10, 11], ONIONS + ["chives"], "Preimineervlieg", "Allium leaf miner",
     "Rijtjes witte stipjes op het blad; later maden of bruine popjes in de schacht of de bol.",
     "Rows of white dots on the leaves; later maggots or brown pupae in the stem or bulb.",
     ["Verwijder aangetaste bladeren en gooi ze niet op de composthoop."],
     ["Remove affected leaves and do not compost them."]),
    ("flea_beetle", "pest", "🪲", [4, 5, 6, 7], [*CABBAGES, "mustard"],
     "Aardvlo", "Flea beetle",
     "Heel veel kleine gaatjes in de bladeren; kleine springende kevertjes.",
     "Lots of tiny holes in the leaves; small jumping beetles.",
     ["Houd de grond vochtig, aardvlooien houden van droogte."],
     ["Keep the soil moist, flea beetles love dry weather."]),
    ("cabbage_root_fly", "pest", "🪰", [4, 5, 6, 7, 8, 9], CABBAGES, "Koolvlieg", "Cabbage root fly",
     "Planten verwelken bij warm weer; maden aan de wortels.", "Plants wilt in warm weather; maggots on the roots.",
     ["Trek zwaar aangetaste planten uit en gooi ze niet op de composthoop.",
      "Aard licht aangetaste planten aan en geef water, dan maken ze nieuwe wortels."],
     ["Pull up badly affected plants and do not compost them.",
      "Earth up lightly affected plants and water them, so they make new roots."]),
    ("black_bean_aphid", "pest", "🐜", [4, 5, 6, 7, 8], BEANS + ["borlotti", "artichoke", "nasturtium"], "Zwarte bonenluis",
     "Black bean aphid",
     "Dichte kolonies zwarte luisjes in de toppen en op de peulen; de groei stopt.",
     "Dense colonies of black aphids in the tips and on the pods; growth stops.",
     ["Knijp de toppen met luis eruit.", "Wrijf de kolonies fijn of spuit ze weg met water."],
     ["Pinch out the tips with aphids.", "Rub out the colonies or hose them off with water."]),
    ("pea_moth", "pest", "🦋", [6, 7, 8], ["pea", "marrowfat_pea", "sugar_snap"], "Erwtenmot", "Pea moth",
     "Kleine witte rupsjes en vraat aan de erwten in de peul.", "Small white caterpillars and eaten peas inside the pods.",
     ["Pluk en controleer de peulen; gooi aangetaste erwten weg."], ["Pick and check the pods; throw away affected peas."]),
    ("asparagus_beetle", "pest", "🪲", [5, 6, 7, 8, 9], ["asparagus"], "Aspergekever", "Asparagus beetle",
     "Zwart-rode kevertjes met gele vlekken en grijze larven; het loof wordt kaal en bruin.",
     "Black and red beetles with yellow spots and grey larvae; the foliage gets bare and brown.",
     ["Raap kevers en larven met de hand."], ["Pick beetles and larvae by hand."]),
    ("colorado_beetle", "pest", "🪲", [5, 6, 7, 8], ["potato", "eggplant", "tomato"], "Coloradokever", "Colorado beetle",
     "Geel-zwart gestreepte kevers en oranje larven die het blad kaal vreten.",
     "Yellow and black striped beetles and orange larvae that strip the leaves.",
     ["Raap kevers, larven en oranje eitjes met de hand."],
     ["Pick beetles, larvae and orange eggs by hand."]),
    ("whitefly", "pest", "🦟", [5, 6, 7, 8, 9], ["tomato", "cucumber", "bell_pepper", "chili_pepper", "eggplant", "kale", "brussels_sprouts"],
     "Witte vlieg", "Whitefly",
     "Wolkjes kleine witte vliegjes als je aan de plant komt; plakkerig blad.",
     "Clouds of tiny white flies when you touch the plant; sticky leaves.",
     ["Hang gele vangplaten op (vooral in de kas).", "Spuit met groene zeep."],
     ["Hang yellow sticky traps (especially in the greenhouse).", "Spray with soft soap."]),
    ("spider_mite", "pest", "🕷️", [6, 7, 8, 9], ["cucumber", "gherkin", "bell_pepper", "chili_pepper", "eggplant", "green_bean", "strawberry", "melon"],
     "Spint", "Spider mite",
     "Fijne gele stipjes op het blad en dunne webjes; vooral in een warme, droge kas.",
     "Fine yellow speckles on the leaves and fine webs; mostly in a warm, dry greenhouse.",
     ["Houd de lucht vochtig, spuit de bladeren af met water.", "Zet roofmijten in (verkrijgbaar bij tuincentra)."],
     ["Keep the air humid, mist the leaves with water.", "Release predatory mites (available at garden centres)."]),
    ("blight", "disease", "🍂", [6, 7, 8, 9], ["potato", "tomato"], "Phytophthora (aardappel- en tomatenziekte)",
     "Late blight",
     "Bruine vlekken op bladeren en stengels, bij tomaten ook bruine plekken op de vruchten; gaat snel bij nat weer.",
     "Brown patches on leaves and stems, on tomatoes also brown patches on the fruit; spreads fast in wet weather.",
     ["Haal zieke bladeren direct weg (niet op de composthoop).",
      "Knip bij aardappels al het loof af als de ziekte doorzet en rooi pas twee weken later."],
     ["Remove diseased leaves at once (do not compost).",
      "If it spreads on potatoes, cut off all foliage and wait two weeks before lifting."]),
    ("powdery_mildew", "disease", "🍄", [6, 7, 8, 9], [*SQUASHES, "cucumber", "pea", "snow_pea", "gherkin", "melon", "strawberry"],
     "Echte meeldauw", "Powdery mildew",
     "Witte, poederachtige laag op de bladeren.", "White, powdery coating on the leaves.",
     ["Geef regelmatig water, droogte maakt het erger.", "Spuit met verdunde melk (1 deel melk op 9 delen water).",
      "Haal de ergste bladeren weg."],
     ["Water regularly, drought makes it worse.", "Spray with diluted milk (1 part milk to 9 parts water).",
      "Remove the worst leaves."]),
    ("downy_mildew", "disease", "🍄", [5, 6, 7, 8, 9, 10], [*LETTUCES, "onion", "red_onion", "shallot", "spinach", "cucumber", "pea"],
     "Valse meeldauw", "Downy mildew",
     "Gele vlekken op de bovenkant van het blad en grijs schimmelpluis aan de onderkant.",
     "Yellow patches on top of the leaves and grey fuzz underneath.",
     ["Haal aangetaste bladeren weg."],
     ["Remove affected leaves."]),
    ("grey_mould", "disease", "🍄", [5, 6, 7, 8, 9, 10], ["strawberry", *LETTUCES, "tomato", "green_bean"],
     "Grauwe schimmel (botrytis)", "Grey mould (botrytis)",
     "Grijs, stoffig schimmelpluis op vruchten, bloemen of bladeren.", "Grey, dusty mould on fruit, flowers or leaves.",
     ["Haal aangetaste delen direct weg."],
     ["Remove affected parts at once."]),
    ("rust", "disease", "🟠", [6, 7, 8, 9, 10], ["leek", "garlic", "onion", "red_onion", "mint", *BEANS],
     "Roest", "Rust",
     "Oranje of bruine puistjes op de bladeren.", "Orange or brown pustules on the leaves.",
     ["Haal aangetaste bladeren weg."],
     ["Remove affected leaves."]),
    ("clubroot", "disease", "🦠", [5, 6, 7, 8, 9], CABBAGES + ["mustard"], "Knolvoet", "Clubroot",
     "Planten verwelken en blijven klein; dikke vergroeide wortels.", "Plants wilt and stay small; thick, swollen roots.",
     ["Graaf zieke planten met wortel uit en gooi ze bij het restafval, niet op de composthoop."],
     ["Dig up diseased plants with their roots and put them in the rubbish bin, not on the compost."]),
    ("blossom_end_rot", "disorder", "🍅", [6, 7, 8, 9], ["tomato", "bell_pepper", *SQUASHES], "Neusrot", "Blossom end rot",
     "Zwarte, ingezonken plek aan de onderkant van de vrucht. Geen ziekte maar te ongelijk water geven.",
     "Black, sunken patch at the bottom of the fruit. Not a disease but uneven watering.",
     ["Geef regelmatig en gelijkmatig water.", "Leg mulch rond de plant om vocht vast te houden."],
     ["Water regularly and evenly.", "Mulch around the plant to keep moisture in."]),
    ("celery_leaf_spot", "disease", "🍂", [7, 8, 9, 10], ["celery", "celeriac", "leaf_celery", "parsley"],
     "Bladvlekkenziekte", "Celery leaf spot",
     "Bruine vlekjes met zwarte puntjes op het blad; bladeren verdorren van buiten naar binnen.",
     "Brown spots with black dots on the leaves; leaves wither from the outside in.",
     ["Haal aangetaste bladeren weg."], ["Remove affected leaves."]),
    ("root_nematodes", "pest", "🪱", [5, 6, 7, 8, 9], ["carrot", "potato", "strawberry", "onion", "leek", "beetroot", "celeriac"],
     "Wortelaaltjes", "Root nematodes",
     "Plekken waar planten klein blijven; vertakte wortels met knobbeltjes of bruine plekjes.",
     "Patches where plants stay small; forked roots with small knots or brown spots.",
     ["Aaltjes in de grond bestrijd je pas met het volgende gewas: zet op die plek iets van een andere familie."],
     ["Nematodes in the soil are only tackled with the next crop: grow another plant family in that spot."]),
    # Months as if in the north, like the others: climate.pest_months() turns them around.
    ("fruit_fly", "pest", "🪰", [4, 5, 6, 7, 8, 9, 10],
     [*FRUITS, *SQUASHES, "cucumber", "melon", "strawberry", "peach", "apricot", "plum", "fig", "apple", "pear"], "Fruitvlieg", "Fruit fly",
     "Kleine prikgaatjes in rijpende vruchten; van binnen maden en rot.",
     "Tiny puncture marks in ripening fruit; maggots and rot inside.",
     ["Doe aangetaste vruchten in een dichte plastic zak en leg die minstens twee weken in de zon. Gooi ze nooit op de composthoop.",
      "Hang een fruitvliegval op om te zien of ze er zijn."],
     ["Seal affected fruit in a plastic bag and leave it in the sun for at least two weeks. Never compost it.",
      "Hang up a fruit fly trap to see whether they are about."]),
    ("bollworm", "pest", "🐛", [4, 5, 6, 7, 8, 9], [*FRUITS, "sweet_corn", *BEANS, "pea", "sugar_snap", "chickpea", "okra"],
     "Bolworm (tomatenrups)", "Bollworm (tomato grub)",
     "Ronde gaten in vruchten, peulen en maiskolven, met een groene of bruine rups erin.",
     "Round holes in fruits, pods and cobs, with a green or brown caterpillar inside.",
     ["Haal de rupsen en aangetaste vruchten met de hand weg.",
      "Spuit bij veel jonge rupsen met een middel op basis van Bacillus thuringiensis, 's avonds."],
     ["Remove the caterpillars and affected fruits by hand.",
      "For many young caterpillars, spray with a product based on Bacillus thuringiensis in the evening."]),
    ("leaf_ladybird", "pest", "🐞", [5, 6, 7, 8, 9], ["potato", "tomato", "eggplant", *SQUASHES, "cucumber", "swiss_chard"],
     "Bladetend lieveheersbeestje", "Leaf-eating ladybird",
     "Dofgekleurde kevers met veel stippen (vaak 26 of 28) en gele, stekelige larven; van het blad blijft een kantwerk van nerven over.",
     "Dull beetles with many spots (often 26 or 28) and yellow, spiny larvae; only a lace of veins is left of the leaf.",
     ["Raap de kevers en larven met de hand. Laat glanzende lieveheersbeestjes met weinig stippen zitten: die eten luizen."],
     ["Pick off the beetles and larvae by hand. Leave shiny ladybirds with few spots alone: they eat aphids."]),
    ("cutworm", "pest", "🐛", [3, 4, 5, 6, 9, 10], [*LETTUCES, *CABBAGES, *FRUITS, "sweet_corn", "beetroot", "green_bean"],
     "Aardrups", "Cutworm",
     "Jonge plantjes liggen 's ochtends afgebeten op de grond; een dikke grijze rups zit vlak onder de aarde.",
     "Young plants lie cut off on the ground in the morning; a fat grey caterpillar hides just below the soil.",
     ["Woel de aarde rond de plant los en haal de rups weg.", "Zoek na het donker met een zaklamp."],
     ["Loosen the soil around the plant and remove the caterpillar.", "Search after dark with a torch."]),
]

MESH = ("Leg meteen na het zaaien of planten insectengaas over het bed en maak de randen goed dicht.",
        "Put insect mesh over the bed right after sowing or planting and close the edges well.")
ROTATE = ("Wissel elk jaar van plek (wisselteelt): poppen in de grond komen anders onder het gaas uit.",
          "Move them to a new bed each year: otherwise pupae in the soil hatch under the mesh.")
AT_BASE = ("Geef 's ochtends water aan de voet.", "Water at the base in the morning.")
SPACE = ("Zorg voor ruimte en luchtige plantafstand.", "Give the plants space and air.")
RESISTANT = ("Kies resistente rassen.", "Choose resistant varieties.")

# What to do before the pest is there.
# Only in Australia and southern Africa.
SOUTHERN = {"fruit_fly", "bollworm", "leaf_ladybird", "cutworm"}
# Not found there, or only locally: the list of exotic pests in the biosecurity plan for the Australian
# vegetable industry (Plant Health Australia), and for the others the distribution as far as known.
NORTHERN = {
    "carrot_fly", "onion_fly", "leek_moth", "allium_leaf_miner", "cabbage_root_fly", "black_bean_aphid", "pea_moth",
    "asparagus_beetle", "colorado_beetle",
}

PREVENT = {
    "fruit_fly": [
        ("Doe fijnmazig insectengaas of een zakje om de vruchten zodra ze gevormd zijn. Laat de vrucht het gaas niet raken.",
         "Put fine insect mesh or a small bag around the fruits as soon as they have formed. Do not let the fruit touch the mesh."),
        ("Raap gevallen fruit elke dag op en oogst zodra het rijp is.", "Pick up fallen fruit every day and harvest as soon as it is ripe.")],
    "bollworm": [("Kijk elke week bij de bloemen en jonge vruchten naar eitjes en kleine rupsjes.",
                  "Check the flowers and young fruits for eggs and small caterpillars every week.")],
    "leaf_ladybird": [("Kijk onder het blad naar groepjes gele eitjes en veeg ze weg.",
                       "Look under the leaves for clusters of yellow eggs and wipe them off.")],
    "cutworm": [("Zet een kraagje van karton om jonge plantjes, een paar centimeter in de grond.",
                 "Put a cardboard collar around young plants, a few centimetres into the soil."),
                ("Haal onkruid weg een paar weken voor je plant.", "Clear weeds a few weeks before you plant.")],
    "aphids": [("Geef niet te veel stikstof, luizen houden van zacht, snel gegroeid blad.",
                "Do not give too much nitrogen, aphids love soft, fast-grown leaves."),
               ("Kijk elke week in de toppen en onder het blad.", "Check the tips and under the leaves every week.")],
    "cabbage_white": [MESH],
    "slugs": [("Geef 's ochtends water in plaats van 's avonds.", "Water in the morning instead of the evening."),
              ("Zet jonge planten pas buiten als ze stevig zijn.", "Only plant out young plants once they are sturdy.")],
    "carrot_fly": [MESH, ("Zaai dun zodat je weinig hoeft uit te dunnen (de geur trekt de vlieg).",
                          "Sow thinly so you hardly need to thin (the smell attracts the fly)."), ROTATE],
    "onion_fly": [MESH, ROTATE],
    "leek_moth": [MESH, ROTATE],
    "allium_leaf_miner": [MESH, ROTATE],
    "flea_beetle": [("Leg insectengaas over jonge plantjes.", "Cover young plants with insect mesh.")],
    "cabbage_root_fly": [
        ("Leg bij het uitplanten een koolkraag om elke stengel: een rondje karton, vilt of tapijt van 8 tot 15 cm, plat op de grond. "
         "De vlieg kan dan geen eitjes bij de stengel leggen.",
         "When planting out, put a collar around each stem: a disc of cardboard, felt or carpet of 8 to 15 cm, flat on the soil. "
         "The fly then cannot lay eggs at the stem."),
        MESH, ROTATE],
    "black_bean_aphid": [("Knijp de top uit tuinbonen zodra de onderste peulen er zijn: daar beginnen de luizen.",
                          "Pinch out the tops of broad beans once the lowest pods are there: that is where the aphids start.")],
    "pea_moth": [("Leg insectengaas over de erwten zodra ze gaan bloeien.", "Cover the peas with insect mesh as soon as they flower."),
                 ("Zaai vroeg een snel ras: dan is de bloei voorbij voordat de mot vliegt.",
                  "Sow a quick variety early: it has finished flowering before the moth flies.")],
    "asparagus_beetle": [("Knip het loof aan het eind van het jaar af en ruim het op: de kevers overwinteren erin.",
                          "Cut down the foliage at the end of the year and clear it away: the beetles overwinter in it.")],
    "root_nematodes": [("Zet elk jaar een andere plantenfamilie in het bed.", "Grow a different plant family in the bed each year.")],
    "colorado_beetle": [("Wissel elk jaar van plek.", "Move them to a new bed each year.")],
    "whitefly": [("Zet in het voorjaar geen planten met witte vlieg in de kas: kijk onder het blad als je ze koopt.",
                  "Do not bring plants with whitefly into the greenhouse in spring: check under the leaves when you buy them.")],
    "spider_mite": [("Laat planten in de kas niet uitdrogen en lucht goed op warme dagen.",
                     "Do not let greenhouse plants dry out and ventilate well on warm days.")],
    "blight": [("Teel tomaten onder een afdak of in de kas.", "Grow tomatoes under cover or in the greenhouse."),
               ("Zet tomaten en aardappels ver uit elkaar.", "Keep tomatoes and potatoes far apart."),
               ("Geef water aan de voet, niet over het blad.", "Water at the base, not over the leaves."), RESISTANT],
    "powdery_mildew": [SPACE, RESISTANT],
    "downy_mildew": [SPACE, AT_BASE, RESISTANT],
    "grey_mould": [("Leg stro onder aardbeien.", "Put straw under strawberries."),
                   ("Zorg voor ventilatie in de kas.", "Ventilate the greenhouse.")],
    "rust": [SPACE, ("Geef niet te veel stikstof.", "Do not give too much nitrogen.")],
    "clubroot": [("Wissel streng: minstens 4 jaar geen kolen op die plek.",
                  "Rotate strictly: no brassicas in that spot for at least 4 years."), ("Bekalk zure grond.", "Lime acid soil."), RESISTANT],
    "blossom_end_rot": [("Laat de grond nooit helemaal uitdrogen, ook niet in de vakantie.",
                         "Never let the soil dry out completely, not even during your holiday.")],
    "celery_leaf_spot": [AT_BASE, SPACE],
}

# Plants that help: plants, proof, nl, en. A plant that is a bad neighbour of a crop is left out by pests.py.
HELPERS = {
    "aphids": [
        (["sweet_alyssum", "phacelia", "dill", "coriander"], "tested",
         "De bloemen lokken zweefvliegen en sluipwespen. Hun larven eten bladluizen. Laat dille en koriander daarvoor bloeien.",
         "The flowers attract hoverflies and parasitic wasps. Their larvae eat aphids. Let dill and coriander flower for this."),
        (["nasturtium"], "tradition", "Lokplant: luizen gaan er graag op zitten. Knip de toppen met luis eraf.",
         "Trap plant: aphids like to settle on it. Cut off the tips with aphids."),
        (["garlic", "chives"], "tradition", "De sterke geur zou bladluizen op afstand houden.",
         "The strong smell is said to keep aphids away."),
    ],
    "cabbage_white": [
        (["thyme", "sage"], "tradition", "De kruidengeur zou de vlinder in de war brengen.", "The herbal scent is said to confuse the butterfly."),
        (["nasturtium"], "tradition", "Lokplant: de vlinder legt er ook eitjes op. Zet hem een stukje van de kolen af en kijk hem na.",
         "Trap plant: the butterfly lays eggs on it too. Put it a little away from the brassicas and check it."),
    ],
    "carrot_fly": [
        (["onion", "onion_seed", "spring_onion"], "tested",
         "Rijen uien tussen de wortels houden de vlieg weg zolang de uien jong zijn en blad maken. Vormen ze een bol, dan stopt het effect.",
         "Rows of onions between the carrots keep the fly away while the onions are young and leafy. Once they form bulbs, the effect stops."),
        (["leek", "chives", "rosemary"], "tradition", "De geur zou de geur van wortelloof verbergen.", "The scent is said to hide the smell of carrot leaves."),
    ],
    "onion_fly": [(["carrot"], "tradition", "Wortels tussen de uien zouden de uienvlieg in de war brengen.",
                   "Carrots between the onions are said to confuse the onion fly.")],
    "leek_moth": [(["carrot", "celery", "celeriac"], "tradition", "De geur zou de preimot afleiden.", "The scent is said to distract the leek moth.")],
    "cabbage_root_fly": [
        (["white_clover"], "tested",
         "Klaver als groen tapijt tussen de kolen: de vlieg legt dan veel minder eitjes dan bij kolen in kale grond.",
         "Clover as a green carpet between the brassicas: the fly then lays far fewer eggs than on brassicas in bare soil."),
        (["garlic", "celery", "celeriac"], "tradition",
         "De sterke geur zou de koolvlieg verjagen. Gebruik het naast een koolkraag of gaas, niet in plaats daarvan.",
         "The strong smell is said to drive away the cabbage root fly. Use it alongside a collar or mesh, not instead of it."),
    ],
    "flea_beetle": [(["lettuce", "spinach"], "tradition", "Bedekken de grond en houden die koel en vochtig; daar houdt de aardvlo niet van.",
                     "They cover the soil and keep it cool and moist, which flea beetles dislike.")],
    "whitefly": [
        (["french_marigold"], "tested",
         "Zet ze tegelijk met de tomaten in de kas. Hun geur houdt witte vlieg weg, maar helpt nauwelijks als de vlieg er al zit.",
         "Plant them in the greenhouse together with the tomatoes. Their scent keeps whitefly away, but hardly helps once the fly is there."),
        (["basil"], "tradition", "De geur zou witte vlieg op afstand houden.", "The scent is said to keep whitefly away."),
    ],
    "black_bean_aphid": [(["savory"], "tradition", "Bonenkruid tussen de bonen zou zwarte luis op afstand houden.",
                          "Savory between the beans is said to keep black aphids away.")],
    "root_nematodes": [(["french_marigold"], "tested",
                        "Zaai een heel bed vol en laat het minstens 3 maanden staan: dat ruimt wortelaaltjes op voor het volgende gewas. "
                        "Een paar plantjes ertussen is niet genoeg.",
                        "Sow a whole bed and leave it for at least 3 months: that clears root nematodes for the next crop. "
                        "A few plants in between are not enough.")],
    "asparagus_beetle": [(["tomato", "parsley"], "tradition", "Zouden de aspergekever op afstand houden.", "They are said to keep the asparagus beetle away.")],
    "grey_mould": [(["garlic", "chives"], "tradition", "Tussen de aardbeien zouden ze schimmel remmen.", "Between strawberries they are said to slow down mould.")],
}


def main() -> None:
    out = []
    for (pid, kind, emoji, months, crops, nl, en, s_nl, s_en, r_nl, r_en) in PESTS:
        half = "south" if pid in SOUTHERN else "north" if pid in NORTHERN else None
        out.append({"id": pid, "kind": kind, "emoji": emoji, **({"hemisphere": half} if half else {}), "months": months, "crops": crops,
                    "name": {"nl": nl, "en": en}, "symptoms": {"nl": s_nl, "en": s_en},
                    "remedies": {"nl": r_nl, "en": r_en},
                    "prevent": {"nl": [nl for nl, _ in PREVENT[pid]], "en": [en for _, en in PREVENT[pid]]},
                    "helpers": [{"plants": plants, "proof": proof, "text": {"nl": nl, "en": en}}
                                for plants, proof, nl, en in HELPERS.get(pid, ())]})
    OUT.write_text(json.dumps({"pests": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(out), "pests")


if __name__ == "__main__":
    main()
