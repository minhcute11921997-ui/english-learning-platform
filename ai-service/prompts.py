"""
Domain-specific visual prompts for the 36 Fine Arts & Crafts vocabulary labels
plus Out-of-Domain (OOD) negative anchors to reject off-topic images accurately.
"""

CLASS_VISUAL_HINTS = {
    "oil painting": [
        "an oil painting on canvas with rich impasto texture and oil pigments",
        "a classic Renaissance or Baroque oil painting artwork",
        "oil paint artwork with deep colors and visible canvas brushwork"
    ],
    "watercolor": [
        "a watercolor painting on textured paper with translucent washes and bleeding pigments",
        "a delicate aquarelle watercolor artwork with soft wet-on-wet layers",
        "watercolor illustration showing light translucent pigment on white paper"
    ],
    "acrylic painting": [
        "a vibrant modern acrylic painting on canvas with bold opaque colors",
        "contemporary acrylic paint artwork with crisp matte or satin edges",
        "bright colorful acrylic painting on stretched canvas"
    ],
    "fresco": [
        "a classical fresco mural painted on wet lime plaster church wall or ceiling",
        "Renaissance buen fresco wall painting on architectural plaster",
        "ancient plaster wall fresco artwork with mineral pigments"
    ],
    "sketch": [
        "a rough pencil or ink sketch drawing on paper with loose gesture lines",
        "an unfinished artist study sketch with graphite hatching lines",
        "hand-drawn line sketch study on sketchbook paper"
    ],
    "mural": [
        "a large-scale outdoor or indoor mural painting covering an entire building wall",
        "monumental street art or architectural wall mural painting",
        "giant colorful mural painted directly onto a public wall"
    ],
    "gouache": [
        "a gouache painting with flat opaque matte watercolor pigment layers",
        "illustration painted in opaque matte gouache paint on paper",
        "dense flat matte color fields characteristic of gouache paint"
    ],
    "tempera": [
        "a medieval or early Renaissance egg tempera painting on wooden panel with gold leaf",
        "traditional tempera religious icon or panel painting with crisp linear detail",
        "egg tempera artwork on gessoed wood panel"
    ],
    "miniature": [
        "an intricate Persian, Mughal, or medieval illuminated miniature painting with tiny fine details",
        "traditional miniature book illustration with ornate borders and flat perspective",
        "highly detailed small-scale miniature manuscript painting"
    ],
    "chiaroscuro": [
        "a dramatic Baroque painting with intense chiaroscuro contrast between bright light and deep shadow",
        "Caravaggio-style chiaroscuro painting illuminated from one sharp light source in darkness",
        "fine art painting showcasing strong light-and-shadow chiaroscuro modeling"
    ],
    "charcoal": [
        "a black-and-white charcoal drawing on paper with deep velvety blacks and smudged shading",
        "expressive vine or compressed charcoal sketch with soft tonal gradients",
        "monochrome charcoal artwork on textured drawing paper"
    ],
    "pastel": [
        "a soft pastel chalk drawing on paper with powdery velvety color strokes",
        "pastel painting with luminous dry chalk pigment texture",
        "artwork drawn with dry pastel sticks on toned paper"
    ],
    "triptych": [
        "a three-panelled triptych painting consisting of a central panel and two side wings",
        "hinged altarpiece triptych artwork divided into three vertical sections",
        "three-part triptych painting displayed side by side"
    ],
    "ceramics": [
        "glazed porcelain or stoneware ceramics vessels, bowls, and decorative ceramic vases",
        "finished high-fired ceramic pottery pieces with shiny glaze",
        "fine art ceramics exhibition of glazed porcelain vases"
    ],
    "pottery": [
        "earthenware clay pottery vessels, rustic terracotta pots, or clay jars on a pottery wheel",
        "hand-thrown unglazed or rustic clay pottery bowls and amphora",
        "traditional handmade clay pottery craft"
    ],
    "lacquerware": [
        "glossy black, red, and gold-inlaid Vietnamese or East Asian lacquerware box, tray, or painting",
        "polished traditional urushi or son mai lacquerware craft inlaid with eggshell or mother-of-pearl",
        "shiny carved or gilded lacquerware decorative object"
    ],
    "embroidery": [
        "hand-stitched silk or cotton embroidery needlework with floral thread patterns on fabric",
        "traditional hand embroidery hoop or embroidered silk tapestry art",
        "close-up of intricate colorful embroidery stitches on cloth"
    ],
    "woodcarving": [
        "intricately carved wooden relief sculpture, ornate woodcarving panel, or carved timber statue",
        "traditional hand-carved woodcraft with chiselled relief motifs",
        "decorative carved wood artwork showing wood grain and chisel detail"
    ],
    "calligraphy": [
        "traditional brush ink calligraphy characters written gracefully on rice paper or parchment",
        "artistic calligraphy lettering with ink brush or nib pen",
        "East Asian or Western ornamental calligraphy scroll artwork"
    ],
    "sculpture": [
        "a three-dimensional marble, bronze, or stone fine art sculpture statue",
        "museum sculpture artwork carved in stone or cast in bronze",
        "standing 3D figurative or abstract sculpture piece"
    ],
    "weaving": [
        "a traditional wooden handloom weaving colorful brocade or silk textile threads",
        "woven patterned fabric on a loom showing warp and weft threads",
        "close-up of handwoven textile weaving craft"
    ],
    "glassblowing": [
        "an artisan blowing molten glowing glass on a blowpipe in a hot glass studio",
        "molten orange glass being shaped at a glassblowing furnace",
        "handblown glassblowing craft in progress"
    ],
    "silversmithing": [
        "ornate handcrafted silver teapot, tray, filigree silverwork, or chased silverware",
        "intricately hammered and engraved artisan silver vessel",
        "traditional silversmithing metalwork object in shiny sterling silver"
    ],
    "jewelry design": [
        "handcrafted fine art jewelry, gemstone ring, gold brooch, or ornate necklace",
        "artisan designed precious metal and gemstone jewelry piece",
        "intricate goldsmith jewelry design with stones and filigree"
    ],
    "leathercraft": [
        "hand-stitched leather bag, wallet, belt, or tooled leather craft with awl and wax thread",
        "artisan leatherworking tools and vegetable-tanned stitched leather goods",
        "craft of hand-sewing and embossing leather items"
    ],
    "quilting": [
        "a colorful patchwork quilt blanket stitched from geometric fabric scraps",
        "hand-stitched quilted textile wall hanging with patterned patchwork blocks",
        "traditional patchwork quilting craft with visible quilting stitches"
    ],
    "printmaking": [
        "woodblock print, linocut, screenprint, or lithograph printmaking artwork and carved block",
        "traditional woodblock printmaking ukiyo-e or folk print on paper",
        "inked printmaking plate or hand-pulled relief print"
    ],
    "engraving": [
        "detailed copperplate intaglio engraving print or metal plate incised with fine hatched lines",
        "classical fine-line metal engraving print with cross-hatching",
        "artisan engraving metal with a burin graver tool"
    ],
    "mosaic": [
        "a colorful mosaic artwork assembled from thousands of tiny glass, stone, or ceramic tesserae tiles",
        "Byzantine gold mosaic or tiled mosaic mural surface",
        "close-up of patterned mosaic tile craft"
    ],
    "basketry": [
        "handwoven bamboo, rattan, or wicker baskets crafted by traditional basketry",
        "artisan woven cane and bamboo basketwork containers",
        "intricate plaited bamboo basketry craft"
    ],
    "tapestry": [
        "a large woven pictorial wool or silk wall tapestry depicting medieval or floral scenes",
        "ornate handwoven textile tapestry hanging on a wall",
        "historical woven tapestry art with intricate figurative motifs"
    ],
    "gilding": [
        "applying ultra-thin gold leaf sheets onto wood, frame, or statue using gilding craft",
        "ornate gilded gold-leaf frame, altar carving, or gold-leafed surface",
        "craft of gold leaf gilding on decorative art"
    ],
    "stonemasonry": [
        "carved architectural stone blocks, gothic stone gargoyles, or stone mason chiselling granite",
        "traditional stonemasonry stonework and carved stone relief",
        "rough-hewn and dressed stone blocks shaped by stonemasonry"
    ],
    "origami": [
        "folded paper origami crane, animal, or geometric polyhedron made from square paper",
        "Japanese origami paper folding art with crisp creases",
        "intricate folded paper sculpture without cuts"
    ],
    "blacksmithing": [
        "glowing red-hot iron hammered on an anvil with tongs at a blacksmith forge",
        "forged wrought iron gate scrollwork and blacksmithing tools",
        "sparks flying as iron is forged in traditional blacksmithing"
    ],
    "digital art": [
        "a vibrant digital art illustration painted with stylus on a graphics tablet using layered digital brushes",
        "contemporary digital painting concept art with crisp luminous lighting and smooth gradients",
        "modern digital artwork created on computer software, not traditional oil or watercolor on paper"
    ],
    "easel": [
        "wooden tripod or H-frame artist studio easel holding a stretched painting canvas",
        "painter working on a wooden easel inside an art studio"
    ],
    "palette knife": [
        "flexible metal painting palette knife spatula with oil paint on a mixing palette",
        "artist spreading thick impasto paint onto canvas with a palette knife"
    ],
    "canvas": [
        "blank stretched cotton or linen painting canvas mounted on wooden stretcher bars",
        "unpainted white primed artist canvas leaning in a studio"
    ],
    "paintbrush": [
        "assortment of wooden artist paintbrushes with hog bristle or sable hair tips in a jar",
        "close-up of fine artist paintbrushes dipped in paint"
    ],
    "sketchbook": [
        "open bound paper sketchbook showing hand-drawn graphite pencil or ink studies",
        "artist sketchbook lying open with drawing pencils"
    ],
    "graphite pencil": [
        "wooden graphite drawing pencils arranged beside shaded pencil hatching",
        "sharp artist graphite pencils 2B 4B 6B for sketching"
    ],
    "portrait": [
        "classical painted portrait of a person's face and upper torso in oil or pastel",
        "fine art museum portrait painting showing expressive facial features"
    ],
    "still life": [
        "still life painting arranging fruit, flowers, glass vessels, and tableware on a cloth",
        "Dutch Golden Age still life oil painting on dark background"
    ],
    "cityscape": [
        "painted urban cityscape showing historic streets, bridges, canals, or city skylines",
        "architectural townscape painting of buildings and squares"
    ],
    "marine art": [
        "maritime marine painting depicting sailing ships on ocean waves and dramatic sky",
        "historic naval seascape artwork with tall ships at sea"
    ],
    "animal painting": [
        "fine art painting featuring horses, dogs, cattle, or wildlife as main subject",
        "classical oil painting of domestic or wild animals in landscape"
    ],
    "history painting": [
        "grand narrative history painting depicting classical mythology, coronation, or historic battle",
        "monumental multi-figure historical oil painting"
    ],
    "self-portrait": [
        "artist self-portrait painting depicting the painter looking directly at the viewer",
        "classical self-portrait oil painting by Rembrandt or Van Gogh"
    ],
    "impressionism": [
        "impressionist oil painting with short broken luminous brushstrokes capturing outdoor sunlight",
        "French Impressionism canvas painting of gardens, water lilies, or street life"
    ],
    "cubism": [
        "cubist modernist painting fragmenting objects into interlocking geometric planes and facets",
        "analytical or synthetic cubism painting with fractured angular perspectives"
    ],
    "kiln": [
        "brick or electric ceramic pottery kiln loaded with bisque and glazed pottery vessels",
        "traditional wood-fired anagama pottery kiln for ceramics"
    ],
    "potter's wheel": [
        "ceramicist hands shaping wet spinning clay on a circular potter's wheel",
        "pottery wheel in a ceramic studio with wet clay vessel"
    ],
    "porcelain": [
        "translucent glazed white or blue-and-white fine porcelain vase, bowl, or teapot",
        "Ming or Meissen high-fired porcelain ceramic artwork"
    ],
    "terracotta": [
        "unglazed reddish-brown baked terracotta clay amphora pot, jar, or figurine",
        "ancient or traditional red earthenware terracotta sculpture and vessels"
    ],
    "stained glass": [
        "colorful leaded stained glass cathedral window or luminous Tiffany glass panel",
        "translucent stained glass mosaic window glowing with sunlight"
    ],
    "celadon": [
        "pale jade-green glazed celadon stoneware bowl or vase with subtle crackle glaze",
        "East Asian Goryeo or Longquan green celadon ceramics"
    ],
    "loom": [
        "traditional wooden handloom frame strung with tight warp and weft threads for weaving",
        "treadle wooden weaving loom in a textile workshop"
    ],
    "chisel": [
        "metal-bladed woodcarving or stone-carving chisels and gouges with wooden handles",
        "artisan hand chisels arranged on a carving workbench"
    ],
    "anvil": [
        "heavy forged iron blacksmith anvil with horn and flat face in a forge",
        "blacksmith anvil standing on a wooden block beside hammers"
    ],
    "wicker": [
        "handwoven natural willow, rattan, or reed wicker basket and furniture weave",
        "plaited wickerwork basket showing open woven strands"
    ],
    "Dong Ho painting": [
        "traditional Vietnamese Dong Ho folk woodblock print on shimmering diep seashell paper",
        "Vietnamese folk woodcut painting of pigs, roosters, or rural festivals"
    ],
    "Bat Trang pottery": [
        "Vietnamese Bat Trang ceramic pottery with cobalt blue floral motifs and crackle glaze",
        "handcrafted porcelain jars and vases from Bat Trang pottery village"
    ],
    "conical hat": [
        "traditional Vietnamese palm-leaf conical hat non la woven with bamboo rings",
        "handcrafted pointed Vietnamese bamboo and palm conical hat"
    ],
    "water puppet": [
        "colorful lacquered wooden Vietnamese water puppet figure performing above water stage",
        "traditional Vietnamese mua roi nuoc wooden puppetry figurine"
    ],
    "paper lantern": [
        "glowing colorful silk or paper lanterns hanging in Hoi An traditional craft style",
        "handcrafted bamboo-ribbed pleated paper and silk lanterns"
    ],
    "silk weaving": [
        "artisanal silk weaving loom interlacing shimmering fine mulberry silk threads",
        "traditional handloom weaving colorful natural silk fabric"
    ],
    "mother-of-pearl inlay": [
        "dark wood or lacquer box inlaid with iridescent mother-of-pearl nacre floral patterns",
        "traditional Vietnamese kham xa cu mother-of-pearl shell inlay craft"
    ]
}

OOD_ANCHORS = [
    [
        "everyday_photo",
        "a casual smartphone snapshot of food, a meal, a coffee cup, or a restaurant table"
    ],
    [
        "animal_pet",
        "a regular photograph of a pet dog, cat, bird, or wild animal"
    ],
    [
        "vehicle_tech",
        "a photo of a car, motorcycle, smartphone, laptop, keyboard, or electronic gadget"
    ],
    [
        "screenshot_ui",
        "a computer or phone screenshot showing software UI, source code, chat messages, or website"
    ],
    [
        "document_text",
        "a photo or scan of a printed book page, invoice, receipt, or spreadsheet"
    ],
    [
        "selfie_casual",
        "a casual modern smartphone selfie or group photo of people smiling at camera"
    ],
    [
        "real_nature_photo",
        "a real-world DSLR camera photograph of mountains, ocean, or city street, not a painting"
    ],
    [
        "fashion_product",
        "an e-commerce product photo of sneakers, t-shirt, or household plastic item on white background"
    ],
    [
        "diagram_chart",
        "a business bar chart, flowchart diagram, mathematical graph, or map"
    ]
]

def build_prompts_for_label(item: dict) -> list[str]:
    word = item["word"]
    hints = CLASS_VISUAL_HINTS.get(word, [])
    prompts = list(hints)
    prompts.append(f"a photo representing the fine arts and crafts term '{word}' ({item.get('topic_name', '')})")
    if item.get("image_alt"):
        prompts.append(f"visual artwork of {word}")
    return prompts
