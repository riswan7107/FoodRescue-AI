"""
Complete authoritative reference data for all 38 districts of Tamil Nadu:
- Official English & Unicode Tamil names
- District HQ latitude & longitude
- Major taluks / towns
- Primary PIN code prefixes
- Official Tamil Nadu district administration portal URL (.nic.in)
"""

TAMIL_NADU_DISTRICTS = [
    {
        "name": "Ariyalur",
        "name_ta": "அரியலூர்",
        "hq_lat": 11.1401,
        "hq_lng": 79.0786,
        "pin_prefixes": ["621"],
        "taluks": ["Ariyalur", "Sendurai", "Udayarpalayam", "Andimadam"],
        "official_portal": "https://ariyalur.nic.in",
    },
    {
        "name": "Chengalpattu",
        "name_ta": "செங்கல்பட்டு",
        "hq_lat": 12.6919,
        "hq_lng": 79.9757,
        "pin_prefixes": ["603", "600"],
        "taluks": ["Chengalpattu", "Cheyyur", "Maduranthakam", "Pallavaram", "Tambaram", "Thirukalukundram", "Thiruporur", "Vandalur"],
        "official_portal": "https://chengalpattu.nic.in",
    },
    {
        "name": "Chennai",
        "name_ta": "சென்னை",
        "hq_lat": 13.0827,
        "hq_lng": 80.2707,
        "pin_prefixes": ["600"],
        "taluks": ["Alandur", "Ambattur", "Aminjikarai", "Ayanavaram", "Egmore", "Guindy", "Madhavaram", "Maduravoyal", "Mambalam", "Mylapore", "Perambur", "Purasawalkam", "Sholinganallur", "Thiruvottiyur", "Tondiarpet", "Velachery"],
        "official_portal": "https://chennai.nic.in",
    },
    {
        "name": "Coimbatore",
        "name_ta": "கோயம்புத்தூர்",
        "hq_lat": 11.0168,
        "hq_lng": 76.9558,
        "pin_prefixes": ["641", "642"],
        "taluks": ["Anaimalai", "Annur", "Coimbatore North", "Coimbatore South", "Kinathukadavu", "Madukkarai", "Mettupalayam", "Perur", "Pollachi", "Sulur", "Valparai"],
        "official_portal": "https://coimbatore.nic.in",
    },
    {
        "name": "Cuddalore",
        "name_ta": "கடலூர்",
        "hq_lat": 11.7480,
        "hq_lng": 79.7714,
        "pin_prefixes": ["607", "608"],
        "taluks": ["Bhuvanagiri", "Chidambaram", "Cuddalore", "Kattumannarkoil", "Kurinjipadi", "Panruti", "Srimushnam", "Thittakudi", "Veppur", "Virudhachalam"],
        "official_portal": "https://cuddalore.nic.in",
    },
    {
        "name": "Dharmapuri",
        "name_ta": "தருமபுரி",
        "hq_lat": 12.1211,
        "hq_lng": 78.1582,
        "pin_prefixes": ["636", "635"],
        "taluks": ["Dharmapuri", "Harur", "Karimangalam", "Nallampalli", "Palacode", "Pappireddipatti", "Pennagaram"],
        "official_portal": "https://dharmapuri.nic.in",
    },
    {
        "name": "Dindigul",
        "name_ta": "திண்டுக்கல்",
        "hq_lat": 10.3673,
        "hq_lng": 77.9803,
        "pin_prefixes": ["624"],
        "taluks": ["Attur", "Dindigul East", "Dindigul West", "Gujiliamparai", "Kodaikanal", "Natham", "Nilakottai", "Oddanchatram", "Palani", "Vedasandur"],
        "official_portal": "https://dindigul.nic.in",
    },
    {
        "name": "Erode",
        "name_ta": "ஈரோடு",
        "hq_lat": 11.3410,
        "hq_lng": 77.7172,
        "pin_prefixes": ["638"],
        "taluks": ["Anthiyur", "Bhavani", "Erode", "Gobichettipalayam", "Kodumudi", "Modakkurichi", "Nambiyur", "Perundurai", "Sathyamangalam", "Thalavadi"],
        "official_portal": "https://erode.nic.in",
    },
    {
        "name": "Kallakurichi",
        "name_ta": "கள்ளக்குறிச்சி",
        "hq_lat": 11.7383,
        "hq_lng": 78.9639,
        "pin_prefixes": ["606", "605"],
        "taluks": ["Chinnasalem", "Kallakurichi", "Kalvarayan Hills", "Sankarapuram", "Tirukoilur", "Ulundurpet"],
        "official_portal": "https://kallakurichi.nic.in",
    },
    {
        "name": "Kancheepuram",
        "name_ta": "காஞ்சிபுரம்",
        "hq_lat": 12.8342,
        "hq_lng": 79.7036,
        "pin_prefixes": ["631", "602"],
        "taluks": ["Kancheepuram", "Kundrathur", "Sriperumbudur", "Uthiramerur", "Walajabad"],
        "official_portal": "https://kancheepuram.nic.in",
    },
    {
        "name": "Kanniyakumari",
        "name_ta": "கன்னியாகுமரி",
        "hq_lat": 8.1833,
        "hq_lng": 77.4119,
        "pin_prefixes": ["629"],
        "taluks": ["Agastheeswaram", "Kalkulam", "Killiyoor", "Thiruvattar", "Thovalai", "Vilavancode", "Nagercoil"],
        "official_portal": "https://kanniyakumari.nic.in",
    },
    {
        "name": "Karur",
        "name_ta": "கரூர்",
        "hq_lat": 10.9601,
        "hq_lng": 78.0766,
        "pin_prefixes": ["639", "621"],
        "taluks": ["Aravakurichi", "Kadavur", "Karur", "Krishnarayapuram", "Kulithalai", "Manmangalam", "Pugalur"],
        "official_portal": "https://karur.nic.in",
    },
    {
        "name": "Krishnagiri",
        "name_ta": "கிருஷ்ணகிரி",
        "hq_lat": 12.5186,
        "hq_lng": 78.2137,
        "pin_prefixes": ["635"],
        "taluks": ["Anchetty", "Bargur", "Denkanikottai", "Hosur", "Krishnagiri", "Pochampalli", "Shoolagiri", "Uthangarai"],
        "official_portal": "https://krishnagiri.nic.in",
    },
    {
        "name": "Madurai",
        "name_ta": "மதுரை",
        "hq_lat": 9.9252,
        "hq_lng": 78.1198,
        "pin_prefixes": ["625"],
        "taluks": ["Kallikudi", "Madurai East", "Madurai North", "Madurai South", "Madurai West", "Melur", "Peraiyur", "Thirumangalam", "Thiruparankundram", "Usilampatti", "Vadipatti"],
        "official_portal": "https://madurai.nic.in",
    },
    {
        "name": "Mayiladuthurai",
        "name_ta": "மயிலாடுதுறை",
        "hq_lat": 11.1024,
        "hq_lng": 79.6550,
        "pin_prefixes": ["609"],
        "taluks": ["Kuthalam", "Mayiladuthurai", "Sirkazhi", "Tharangambadi"],
        "official_portal": "https://mayiladuthurai.nic.in",
    },
    {
        "name": "Nagapattinam",
        "name_ta": "நாகப்பட்டினம்",
        "hq_lat": 10.7672,
        "hq_lng": 79.8449,
        "pin_prefixes": ["611", "614"],
        "taluks": ["Kilvelur", "Nagapattinam", "Thirukkuvalai", "Vedaranyam"],
        "official_portal": "https://nagapattinam.nic.in",
    },
    {
        "name": "Namakkal",
        "name_ta": "நாமக்கல்",
        "hq_lat": 11.2189,
        "hq_lng": 78.1674,
        "pin_prefixes": ["637"],
        "taluks": ["Kolli Hills", "Kumarapalayam", "Mohanur", "Namakkal", "Paramathi Velur", "Rasipuram", "Sendamangalam", "Tiruchengode"],
        "official_portal": "https://namakkal.nic.in",
    },
    {
        "name": "Nilgiris",
        "name_ta": "நீலகிரி",
        "hq_lat": 11.4102,
        "hq_lng": 76.6950,
        "pin_prefixes": ["643"],
        "taluks": ["Coonoor", "Gudalur", "Kotagiri", "Kundah", "Pandalur", "Udhagamandalam"],
        "official_portal": "https://nilgiris.nic.in",
    },
    {
        "name": "Perambalur",
        "name_ta": "பெரம்பலூர்",
        "hq_lat": 11.2342,
        "hq_lng": 78.8807,
        "pin_prefixes": ["621"],
        "taluks": ["Alathur", "Kunnam", "Perambalur", "Veppanthattai"],
        "official_portal": "https://perambalur.nic.in",
    },
    {
        "name": "Pudukkottai",
        "name_ta": "புதுக்கோட்டை",
        "hq_lat": 10.3833,
        "hq_lng": 78.8001,
        "pin_prefixes": ["622", "614"],
        "taluks": ["Alangudi", "Aranthangi", "Avudaiyarkoil", "Gandarvakottai", "Illuppur", "Karambakkudi", "Kulathur", "Manamelkudi", "Ponnamaravathi", "Pudukkottai", "Thirumayam", "Viralimalai"],
        "official_portal": "https://pudukkottai.nic.in",
    },
    {
        "name": "Ramanathapuram",
        "name_ta": "ராமநாதபுரம்",
        "hq_lat": 9.3639,
        "hq_lng": 78.8395,
        "pin_prefixes": ["623"],
        "taluks": ["Kadaladi", "Kamuthi", "Kilakarai", "Mudukulathur", "Paramakudi", "Rajasingamangalam", "Ramanathapuram", "Rameswaram", "Tiruvadanai"],
        "official_portal": "https://ramanathapuram.nic.in",
    },
    {
        "name": "Ranipet",
        "name_ta": "ராணிப்பேட்டை",
        "hq_lat": 12.9275,
        "hq_lng": 79.3333,
        "pin_prefixes": ["632", "631"],
        "taluks": ["Arakkonam", "Arcot", "Kalavai", "Nemili", "Sholinghur", "Walajah"],
        "official_portal": "https://ranipet.nic.in",
    },
    {
        "name": "Salem",
        "name_ta": "சேலம்",
        "hq_lat": 11.6643,
        "hq_lng": 78.1460,
        "pin_prefixes": ["636"],
        "taluks": ["Attur", "Edappadi", "Gangavalli", "Kadayampatti", "Mettur", "Omalur", "Pethanaickenpalayam", "Salem", "Salem South", "Salem West", "Sankari", "Thalaivasal", "Vazhapadi", "Yercaud"],
        "official_portal": "https://salem.nic.in",
    },
    {
        "name": "Sivaganga",
        "name_ta": "சிவகங்கை",
        "hq_lat": 9.8433,
        "hq_lng": 78.4809,
        "pin_prefixes": ["630"],
        "taluks": ["Devakottai", "Ilayangudi", "Kalayarkoil", "Karaikudi", "Manamadurai", "Singampunari", "Sivaganga", "Thiruppattur", "Thiruppuvanam"],
        "official_portal": "https://sivaganga.nic.in",
    },
    {
        "name": "Tenkasi",
        "name_ta": "தென்காசி",
        "hq_lat": 8.9594,
        "hq_lng": 77.3161,
        "pin_prefixes": ["627"],
        "taluks": ["Alangulam", "Kadayanallur", "Sankarankovil", "Shenkottai", "Sivagiri", "Tenkasi", "Thiruvengadam", "Veerakeralampudur"],
        "official_portal": "https://tenkasi.nic.in",
    },
    {
        "name": "Thanjavur",
        "name_ta": "தஞ்சாவூர்",
        "hq_lat": 10.7870,
        "hq_lng": 79.1378,
        "pin_prefixes": ["613", "612", "614"],
        "taluks": ["Budalur", "Kumbakonam", "Orathanadu", "Papanasam", "Pattukkottai", "Peravurani", "Thanjavur", "Thiruvaiyaru", "Thiruvidaimarudur"],
        "official_portal": "https://thanjavur.nic.in",
    },
    {
        "name": "Theni",
        "name_ta": "தேனி",
        "hq_lat": 10.0104,
        "hq_lng": 77.4768,
        "pin_prefixes": ["625"],
        "taluks": ["Andipatti", "Bodinayakanur", "Periyakulam", "Theni", "Uthamapalayam"],
        "official_portal": "https://theni.nic.in",
    },
    {
        "name": "Thoothukudi",
        "name_ta": "தூத்துக்குடி",
        "hq_lat": 8.7642,
        "hq_lng": 78.1348,
        "pin_prefixes": ["628"],
        "taluks": ["Eral", "Ettayapuram", "Kayathar", "Kovilpatti", "Ottapidaram", "Sathankulam", "Srivaikuntam", "Thoothukudi", "Tiruchendur", "Vilathikulam"],
        "official_portal": "https://thoothukudi.nic.in",
    },
    {
        "name": "Tiruchirappalli",
        "name_ta": "திருச்சிராப்பள்ளி",
        "hq_lat": 10.7905,
        "hq_lng": 78.7047,
        "pin_prefixes": ["620", "621"],
        "taluks": ["Lalgudi", "Manachanallur", "Manapparai", "Marungapuri", "Musiri", "Srirangam", "Thiruverumbur", "Thottiyam", "Thuraiyur", "Tiruchirappalli East", "Tiruchirappalli West"],
        "official_portal": "https://tiruchirappalli.nic.in",
    },
    {
        "name": "Tirunelveli",
        "name_ta": "திருநெல்வேலி",
        "hq_lat": 8.7139,
        "hq_lng": 77.7567,
        "pin_prefixes": ["627"],
        "taluks": ["Ambasamudram", "Cheranmahadevi", "Manur", "Nanguneri", "Palayamkottai", "Radhapuram", "Thisayanvilai", "Tirunelveli"],
        "official_portal": "https://tirunelveli.nic.in",
    },
    {
        "name": "Tirupathur",
        "name_ta": "திருப்பத்தூர்",
        "hq_lat": 12.4966,
        "hq_lng": 78.5678,
        "pin_prefixes": ["635"],
        "taluks": ["Ambur", "Natrampalli", "Tirupathur", "Vaniyambadi"],
        "official_portal": "https://tirupathur.nic.in",
    },
    {
        "name": "Tiruppur",
        "name_ta": "திருப்பூர்",
        "hq_lat": 11.1085,
        "hq_lng": 77.3411,
        "pin_prefixes": ["641", "638", "642"],
        "taluks": ["Avinashi", "Dharapuram", "Kangeyam", "Madathukulam", "Palladam", "Tiruppur North", "Tiruppur South", "Udumalaipettai", "Uthukuli"],
        "official_portal": "https://tiruppur.nic.in",
    },
    {
        "name": "Tiruvallur",
        "name_ta": "திருவள்ளூர்",
        "hq_lat": 13.1438,
        "hq_lng": 79.9089,
        "pin_prefixes": ["602", "601", "600"],
        "taluks": ["Avadi", "Gummidipoondi", "Pallipattu", "Ponneri", "Poonamallee", "R.K. Pet", "Tiruvallur", "Tiruttani", "Uthukottai"],
        "official_portal": "https://tiruvallur.nic.in",
    },
    {
        "name": "Tiruvannamalai",
        "name_ta": "திருவண்ணாமலை",
        "hq_lat": 12.2253,
        "hq_lng": 79.0747,
        "pin_prefixes": ["606", "604", "632"],
        "taluks": ["Arni", "Chengam", "Chetpet", "Cheyyar", "Jamunamarathur", "Kalasapakkam", "Kilpennathur", "Polur", "Thandrampet", "Tiruvannamalai", "Vandavasi", "Vembakkam"],
        "official_portal": "https://tiruvannamalai.nic.in",
    },
    {
        "name": "Tiruvarur",
        "name_ta": "திருவாரூர்",
        "hq_lat": 10.7725,
        "hq_lng": 79.6368,
        "pin_prefixes": ["610", "614"],
        "taluks": ["Koothanallur", "Kudavasal", "Mannargudi", "Nannilam", "Needamangalam", "Thiruthuraipoondi", "Tiruvarur", "Valangaiman"],
        "official_portal": "https://tiruvarur.nic.in",
    },
    {
        "name": "Vellore",
        "name_ta": "வேலூர்",
        "hq_lat": 12.9165,
        "hq_lng": 79.1325,
        "pin_prefixes": ["632"],
        "taluks": ["Anaicut", "Gudiyatham", "Katpadi", "K.V. Kuppam", "Pernambut", "Vellore"],
        "official_portal": "https://vellore.nic.in",
    },
    {
        "name": "Viluppuram",
        "name_ta": "விழுப்புரம்",
        "hq_lat": 11.9401,
        "hq_lng": 79.4861,
        "pin_prefixes": ["605", "604"],
        "taluks": ["Gingee", "Kandachipuram", "Marakkanam", "Melmalayanur", "Thiruvennainallur", "Tindivanam", "Vanur", "Vikravandi", "Viluppuram"],
        "official_portal": "https://viluppuram.nic.in",
    },
    {
        "name": "Virudhunagar",
        "name_ta": "விருதுநகர்",
        "hq_lat": 9.5680,
        "hq_lng": 77.9624,
        "pin_prefixes": ["626"],
        "taluks": ["Aruppukkottai", "Kariapatti", "Rajapalayam", "Sattur", "Sivakasi", "Srivilliputhur", "Tiruchuli", "Vembakottai", "Virudhunagar", "Watrap"],
        "official_portal": "https://virudhunagar.nic.in",
    },
]

DISTRICT_MAP = {d["name"].lower(): d for d in TAMIL_NADU_DISTRICTS}
DISTRICT_TAMIL_MAP = {d["name_ta"]: d for d in TAMIL_NADU_DISTRICTS}

# Common English/Tamil spelling aliases for smart bilingual search
DISTRICT_ALIASES = {
    "trichy": "Tiruchirappalli",
    "trichinopoly": "Tiruchirappalli",
    "kovai": "Coimbatore",
    "cbe": "Coimbatore",
    "tuticorin": "Thoothukudi",
    "tanjore": "Thanjavur",
    "nellai": "Tirunelveli",
    "ooty": "Nilgiris",
    "udhagamandalam": "Nilgiris",
    "kanyakumari": "Kanniyakumari",
    "nagercoil": "Kanniyakumari",
    "kanchipuram": "Kancheepuram",
    "villupuram": "Viluppuram",
    "tirupur": "Tiruppur",
    "thiruvallur": "Tiruvallur",
    "thiruvannamalai": "Tiruvannamalai",
    "thiruvarur": "Tiruvarur",
    "sivagangai": "Sivaganga",
    "tirupattur": "Tirupathur",
    "madras": "Chennai",
}


def resolve_district(query: str):
    """Resolve an English name, Tamil name, or alias to a canonical district dict."""
    if not query:
        return None
    q = query.strip()
    if q in DISTRICT_TAMIL_MAP:
        return DISTRICT_TAMIL_MAP[q]
    ql = q.lower()
    if ql in DISTRICT_MAP:
        return DISTRICT_MAP[ql]
    if ql in DISTRICT_ALIASES:
        return DISTRICT_MAP.get(DISTRICT_ALIASES[ql].lower())
    for d in TAMIL_NADU_DISTRICTS:
        if ql in d["name"].lower() or q in d["name_ta"]:
            return d
        for t in d["taluks"]:
            if ql == t.lower():
                return d
    return None


def find_districts_by_pin(pin_code: str):
    """Match Tamil Nadu district(s) by 3-digit PIN prefix."""
    pin = "".join(ch for ch in str(pin_code) if ch.isdigit())
    if len(pin) < 3:
        return []
    prefix = pin[:3]
    return [d for d in TAMIL_NADU_DISTRICTS if prefix in d["pin_prefixes"]]
