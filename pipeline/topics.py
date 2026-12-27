"""Consumer topics, post formats and sponsorship wording, from public post text."""
import re

# topic: (label for the memo, keyword pattern). Order matters: first match in the
# title wins, then the topic with most matches in the tags.
TOPICS = {
    "skincare": ("skincare", r"skin ?care|sunscreen|acne|moisturi[sz]er|face mask|glowing skin|serum|cleanser|pimples?|dark spots"),
    "makeup": ("makeup", r"make ?up|lipstick|foundation|eyeshadow|eyeliner|mascara|contour|concealer|palette|grwm|get ready with me"),
    "haircare": ("hair care", r"hair ?care|hair ?styles?|haircut|hair growth|natural hair|curly hair|shampoo|braids?|wigs?|hair colou?r"),
    "nails": ("nails", r"nail art|nails?|manicure|nail polish"),
    "fashion": ("fashion", r"fashion|outfits?|ootd|lookbook|clothing|try[ -]on|thrift|streetwear|what i wore"),
    "sneakers": ("sneakers", r"sneakers?|jordans?|yeezys?|nike|adidas"),
    "jewellery": ("jewellery and watches", r"jewell?ery|watches|rolex|earrings?|necklaces?"),
    "home_workout": ("home workouts", r"home workout|no equipment|abs workout|hiit|workout at home|belly fat|cardio"),
    "gym": ("gym and strength", r"gym|bodybuilding|bench press|deadlift|squats?|muscle|powerlifting|workout"),
    "yoga": ("yoga and wellness", r"yoga|meditation|mindfulness|pilates|stretching"),
    "nutrition": ("nutrition and diet", r"weight loss|keto|diet|protein|calories|healthy eating|vegan|meal prep"),
    "running": ("running and cycling", r"running|marathon|cycling|bicycle|bikepacking|triathlon|mtb"),
    "baking": ("baking and desserts", r"cakes?|baking|cookies?|desserts?|cupcakes?|chocolate|bread"),
    "recipes": ("cooking and recipes", r"recipes?|cooking|how to cook|cook with|chicken|curry|biryani|pasta|kitchen"),
    "street_food": ("street food and tasting", r"street food|mukbang|taste test|food challenge|eating|restaurants?|food review|food tour"),
    "drinks": ("coffee and drinks", r"coffee|cocktails?|tea|smoothies?|juice|beer|wine"),
    "smartphones": ("smartphones", r"iphone|samsung|galaxy|oneplus|xiaomi|redmi|smartphones?|android|pixel \d|huawei|realme"),
    "laptops_pc": ("laptops and PCs", r"laptops?|macbook|gaming pc|pc build|graphics card|rtx|gtx|ryzen|intel|cpu"),
    "audio": ("headphones and audio", r"headphones?|earbuds|airpods|speakers?|microphones?|bluetooth"),
    "cameras": ("cameras and photography", r"cameras?|photography|lens|canon|nikon|gopro|drones?|dji|vlogging gear"),
    "smart_home": ("smart home", r"smart home|alexa|google home|smart tv|robot vacuum|raspberry pi|arduino"),
    "mobile_games": ("mobile games", r"pubg mobile|free fire|clash (?:of clans|royale)|brawl stars|mobile legends|mobile game"),
    "battle_royale": ("battle royale games", r"fortnite|pubg|apex legends|warzone"),
    "sandbox_games": ("Minecraft and Roblox", r"minecraft|roblox|terraria"),
    "sports_games": ("sports games", r"fifa \d+|nba ?2k|madden|efootball|pes \d+|wwe 2k"),
    "other_games": ("other video games", r"gameplay|walkthrough|let'?s play|gta|call of duty|playstation|ps4|xbox|nintendo|pokemon|overwatch|league of legends"),
    "cars": ("cars", r"cars?|bmw|toyota|honda|mustang|supercars?|car review|drift|tesla|engine"),
    "motorbikes": ("motorbikes", r"motorcycles?|motorbikes?|yamaha|royal enfield|harley|ktm|superbike"),
    "travel": ("travel", r"travel|trip|backpacking|hotel|flight|airport|things to do|road trip|itinerary"),
    "outdoors": ("camping and outdoors", r"camping|hiking|fishing|hunting|survival|bushcraft|kayak"),
    "study": ("study and exams", r"study with me|study tips|exams?|college|university|students?|sat prep|jee|neet|homework|ielts"),
    "languages": ("language learning", r"learn english|english grammar|vocabulary|learn (?:spanish|french|german|japanese|korean|hindi)|pronunciation"),
    "coding": ("coding and software", r"python|javascript|programming|coding|web development|java tutorial|machine learning|excel|photoshop"),
    "personal_finance": ("personal finance", r"invest(?:ing|ment)?|stock market|stocks|credit cards?|save money|passive income|budgeting|real estate|bitcoin|crypto"),
    "careers": ("careers and business", r"entrepreneurs?|small business|marketing|job interview|resume|dropshipping|startup|productivity"),
    "home_decor": ("home and decor", r"home decor|room tour|house tour|interior design|cleaning|clean with me|organi[sz](?:e|ation|ing)|ikea|bedroom"),
    "diy_crafts": ("DIY and crafts", r"diy|crafts?|crochet|knitting|sewing|slime|origami|handmade|life hacks"),
    "woodwork_tools": ("tools and woodwork", r"woodworking|tools?|welding|plumbing|carpentry|3d print(?:er|ing)"),
    "gardening": ("gardening", r"garden(?:ing)?|plants?|vegetables|farm(?:ing)?|greenhouse"),
    "parenting": ("family and parenting", r"baby|pregnan(?:t|cy)|parenting|mom life|newborn|toddlers?|family vlog"),
    "kids_toys": ("toys", r"toys?|lego|barbie|dolls?|hot wheels|play doh|unboxing toys"),
    "pets": ("pets", r"dogs?|cats?|puppy|kittens?|aquarium|pets?"),
    "music_making": ("learning music", r"guitar|piano|drums?|music production|fl studio|ukulele|bass cover"),
    "books": ("books", r"book review|books|booktube|reading vlog|book haul"),
    "movies_tv": ("films and TV", r"movie review|trailer|netflix|marvel|film|star wars|game of thrones|anime|tv show"),
}
KEYS = list(TOPICS)
_ALL = re.compile("|".join(rf"(?P<{k}>\b(?:{p})\b)" for k, (_, p) in TOPICS.items()), re.I)

FORMATS = {
    "review": r"reviews?|vs\.?|versus|unboxing|first impressions?|worth it|best \w+|top \d+|haul|comparison",
    "tutorial": r"how to|tutorial|diy|tips|guide|learn|recipe|routine|explained|beginners?|step by step",
    "vlog": r"vlogs?|day in (?:my|the) life|grwm|with me|my \w+ (?:day|week|trip)|storytime|q&a|challenge",
}
_FORMAT = re.compile("|".join(rf"(?P<{k}>\b(?:{p})\b)" for k, p in FORMATS.items()), re.I)
_SPONSOR = re.compile(r"sponsored by|paid partnership|in partnership with|thanks to [\w .&']{2,40} for sponsoring|"
                      r"#ad\b|#sponsored|use (?:my )?code\b|promo code|discount code|\d+% off", re.I)


def topic_of(title, tags=""):
    m = _ALL.search(title or "")
    if m:
        return m.lastgroup
    counts = {}
    for m in _ALL.finditer((tags or "")[:250]):
        counts[m.lastgroup] = counts.get(m.lastgroup, 0) + 1
    # One stray tag is not a topic.
    best = max(counts, key=counts.get, default=None)
    return best if best and counts[best] >= 2 else "none"


def format_of(title):
    m = _FORMAT.search(title or "")
    return m.lastgroup if m else "other"


def sponsored(description):
    return bool(_SPONSOR.search(description or ""))


def label(topic):
    return TOPICS[topic][0] if topic in TOPICS else "other topics"
