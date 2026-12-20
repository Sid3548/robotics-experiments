"""Author-labelled material data. Fixed priors; never fitted to grasp outcomes."""
import csv,json,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
# Each list has 24 distinct training objects. Test object names excluded.
NAMES={
'foam_sponge':'''foam earplug;foam packing peanut;foam knee pad;foam microphone windscreen;foam paint roller;foam hair roller;foam pool noodle segment;foam sandal insert;foam door seal;foam polishing pad;foam cosmetic wedge;foam draft stopper;foam camping cushion;foam wrist rest;foam yoga block;foam dish drying mat;foam weatherstrip;foam corner protector;foam exercise mat roll;foam craft sheet;foam filter insert;foam sleep mask;foam mailing insert;foam pet bed cushion''',
'soft_food':'''silken custard square;mashed potato scoop;cooked polenta slice;steamed dumpling;soft cheese wedge;gelatin dessert cube;marshmallow;butter pat;ripe brie portion;cooked gnocchi;soft cheesecake portion;steamed rice cake;fluffy omelet piece;mochi sweet;soft fudge square;chilled mousse portion;cooked ravioli;soft pudding portion;cream cheese block;cooked potato chunk;fresh paneer cube;soft biscuit dough;uncooked pastry dough;soft jelly candy''',
'soft_fruit':'''ripe peach;ripe plum;ripe nectarine;ripe apricot;ripe pear;ripe mango;ripe papaya slice;ripe kiwi;strawberry;blackberry;blueberry;mulberry;ripe fig;ripe guava;ripe persimmon;ripe passion fruit pulp pouch;lychee flesh;peeled melon slice;ripe cherry;ripe grape cluster;soft date;ripe starfruit;ripe dragonfruit slice;ripe jackfruit pod''',
'firm_fruit_veg':'''green apple;unripe pear;small potato;sweet potato;carrot;beetroot;turnip;parsnip;radish;cucumber;zucchini;bell pepper;small eggplant;broccoli stalk;cauliflower floret;corn cob;ginger root;onion;garlic bulb;lemon;lime;pomegranate;unripe plantain;small butternut squash''',
'paper_cardboard':'''cardboard cereal carton;cardboard tissue carton;cardboard gift box;cardboard coaster;cardboard bookmark;paper envelope;paper napkin stack;folded paper fan;paper party hat;paper greeting card;paper shopping sack;paper filter cone;paper muffin liner;paper origami crane;paper index card stack;paper receipt roll;cardboard mailing tube;cardboard sleeve;cardboard puzzle piece;cardboard drink carrier;paper cupcake wrapper;paper lampshade;paper tissue bundle;cardboard packaging corner''',
'plastic_thin_hollow':'''empty plastic yogurt tub;empty plastic detergent jug;empty plastic food tray;empty plastic takeaway tub;empty plastic plant pot;plastic disposable plate;plastic funnel;plastic measuring jug;plastic watering can;plastic clamshell package;plastic blister pack;plastic storage bin;plastic bucket;plastic laundry scoop;plastic colander;plastic pill container;plastic zip pouch;plastic produce punnet;plastic deli tub;plastic toothbrush cover;plastic soap dish;plastic seedling tray;plastic dustpan;plastic hanging basket''',
'plastic_solid':'''plastic comb;plastic ruler;plastic chess knight;plastic domino;plastic toy building block;plastic door wedge;plastic cable clip;plastic guitar pick;plastic hairbrush body;plastic clothes peg;plastic measuring spoon;plastic sewing thimble;plastic wall plug;plastic spatula;plastic crochet hook;plastic curtain ring;plastic cabinet knob;plastic scraper;plastic cutlery fork;plastic toy figurine;plastic game token;plastic wheel spacer;plastic drain stopper;plastic pegboard hook''',
'glass':'''glass jam jar;glass vase;glass perfume vial;glass candle holder;glass ashtray;glass lens;glass prism;glass paperweight;glass photo frame pane;glass marble;glass light bulb;glass ornament;glass butter dish;glass sugar bowl;glass carafe;glass tea saucer;glass casserole lid;glass spice jar;glass pipette;glass test tube;glass aquarium ornament;glass dessert bowl;glass measuring cylinder;glass flower frog''',
'ceramic':'''ceramic dinner plate;ceramic saucer;ceramic soup bowl;ceramic ramekin;ceramic tile;ceramic trivet;ceramic incense holder;ceramic teapot lid;ceramic vase;ceramic flowerpot;ceramic spoon rest;ceramic figurine;ceramic cabinet knob;ceramic chopstick rest;ceramic pestle;ceramic mortar;ceramic pie dish;ceramic napkin ring;ceramic soap tray;ceramic sugar bowl;ceramic eggcup;ceramic tart pan;ceramic butter dish;ceramic aroma diffuser''',
'wood':'''wooden coaster;wooden spoon;wooden spatula;wooden toy cube;wooden clothes peg;wooden dowel;wooden pencil;wooden rolling pin;wooden chopstick;wooden curtain ring;wooden cabinet knob;wooden door wedge;wooden picture frame;wooden cutting board;wooden chess rook;wooden hairbrush body;wooden butter paddle;wooden craft stick;wooden thread spool;wooden napkin ring;wooden incense holder;wooden drawer pull;wooden tea scoop;wooden lid''',
'metal_solid':'''steel wrench;steel bolt;steel hex nut;steel washer;steel screwdriver shaft;steel nail;steel hinge;steel doorstop;steel hook;steel padlock;iron horseshoe;iron stove trivet;iron paperweight;iron machine key;steel sewing needle;steel chisel;steel punch;steel file;steel socket;steel clamp jaw;steel chain link;steel bearing race;steel anchor bracket;solid brass cabinet knob''',
'metal_hollow':'''empty aluminum beverage can;empty steel food can;empty metal biscuit tin;empty metal tea caddy;aluminum foil tray;aluminum tart mold;thin steel funnel;thin metal measuring jug;metal mesh strainer;metal watering can;hollow steel tube;metal lampshade;metal cookie cutter;aluminum cup;thin brass bell;metal travel mug;metal pie pan;steel empty spice tin;metal sieve;metal pail;aluminum camping bowl;thin steel ladle;metal dustpan;hollow metal curtain rod''',
'brittle_shell':'''walnut shell;pistachio shell;peanut shell;hazelnut shell;pecan shell;almond shell;macadamia shell;acorn shell;chestnut shell;coconut shell shard;dried sea urchin shell;empty snail shell;empty clam shell;empty mussel shell;empty oyster shell;scallop shell;dried crab shell;dried prawn shell;hollow chocolate ornament;sugar candy shell;meringue shell;wafer cone;crisp fortune cookie;dried seed pod''',
'fabric_plush':'''cotton washcloth;cotton sock;wool mitten;wool scarf;felt coaster;fleece headband;cotton oven mitt;silk handkerchief;linen napkin;knitted wool cap;small plush cushion;velvet pouch;canvas pencil pouch;denim patch;cotton wristband;fleece bootie;crocheted doily;fabric scrunchie;felt toy star;cotton potholder;knitted dishcloth;soft fabric wallet;cloth reusable mask;quilted eyeglass pouch''',
'granular_bag':'''bag of lentils;bag of dried beans;bag of quinoa;bag of couscous;bag of oats;bag of barley;bag of millet;bag of cornmeal;bag of flour;bag of sugar;bag of table salt;bag of coffee beans;bag of ground coffee;bag of birdseed;bag of sunflower seeds;bag of pumpkin seeds;bag of sesame seeds;bag of dried peas;bag of popcorn kernels;bag of dry pet kibble;bag of potting gravel;bag of play sand;bag of craft beads;bag of dried chickpeas''',
'liquid_filled_container':'''carton of milk;carton of orange juice;jug of lemonade;jug of iced tea;pouch of applesauce;pouch of liquid soup;sealed tub of yogurt;jar of honey;jar of maple syrup;can of coconut milk;can of condensed milk;can of sparkling soda;tin of olive oil;tub of liquid detergent;carton of vegetable stock;pouch of cooking sauce;jar of jam;jar of molasses;can of fruit juice;tub of cream;carton of kefir;can of iced coffee;sealed cup of kefir;pouch of fruit puree'''
}
# class, hardness rank, density, mu, fragility rank, fill fraction, representative dimensions
PRIORS=[
('foam_sponge',15,40,.8,65,1,(.08,.06,.03)),
('soft_food',20,950,.55,80,.85,(.06,.06,.03)),
('soft_fruit',30,900,.55,85,.65,(.06,.06,.05)),
('firm_fruit_veg',50,950,.6,50,.65,(.06,.06,.07)),
('paper_cardboard',35,700,.5,85,.02,(.10,.10,.03)),
('plastic_thin_hollow',45,950,.4,60,.05,(.07,.07,.10)),
('plastic_solid',70,1050,.45,15,.7,(.04,.04,.10)),
('glass',90,2500,.25,45,.12,(.07,.07,.10)),
('ceramic',90,2300,.45,45,.3,(.08,.08,.04)),
('wood',65,650,.55,20,.7,(.08,.04,.025)),
('metal_solid',100,7800,.5,0,.65,(.05,.03,.08)),
('metal_hollow',85,2700,.4,40,.06,(.07,.07,.10)),
('brittle_shell',80,1100,.45,70,.65,(.04,.04,.04)),
('fabric_plush',10,120,.8,30,.5,(.08,.08,.04)),
('granular_bag',40,800,.45,40,.8,(.08,.08,.10)),
('liquid_filled_container',70,1000,.45,40,.8,(.07,.07,.10))]
LABELS={'paper_airplane':'paper_cardboard','paper_cup':'paper_cardboard','dried_yuba':'brittle_shell','raspberry':'soft_fruit','hard_taco':'brittle_shell','mandarin':'firm_fruit_veg','stuffed_toy':'fabric_plush','cup_water':'liquid_filled_container','bag_noodles':'granular_bag','avocado':'soft_fruit','spray_bottle':'liquid_filled_container','bag_rice':'granular_bag','sponge':'foam_sponge','egg_raw':'brittle_shell','egg_boiled':'brittle_shell','tofu':'soft_food','bread':'soft_food','chips_bag':'granular_bag','banana':'soft_fruit','tomato':'soft_fruit','stress_ball':'foam_sponge','pen':'plastic_solid','knife':'plastic_solid','bottle_empty':'plastic_thin_hollow','dumbbell':'metal_solid','brick_real':'ceramic','brick_foam':'foam_sponge','opaque_empty':'plastic_thin_hollow','opaque_full':'liquid_filled_container','ball_hollow':'metal_hollow','ball_solid':'metal_solid','pan_handle':'metal_solid','soap':'out_of_taxonomy','wet_glass':'glass','ice_cube':'out_of_taxonomy','water_1l':'liquid_filled_container'}
# Soap and ice lack exact classes: no exact class assigned; held-out classification counts both as errors.
def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
def main():
    obs=list(csv.DictReader((ROOT/'objects.csv').open()));test={norm(o['name']) for o in obs}
    assert set(LABELS)=={o['object_id'] for o in obs}
    rng=np.random.default_rng(91030);train=[];prior=[]
    for cls,h,density,mu,frag,fill,dims in PRIORS:
        names=NAMES[cls].split(';');assert len(names)==24,(cls,len(names))
        prior.append(dict(material_class=cls,hardness_pct=h,stiffness_N_per_m=10**(2+4*h/100),density_kg_m3=density,mu=mu,fragility_pct=frag,max_safe_squeeze_N=500*10**(-3*frag/100),fill_factor=fill,source='estimate: author knowledge; ordinal ranks, not measured population percentiles'))
        for n in names:
            assert norm(n) not in test,n
            xyz=np.round(np.array(dims)*rng.uniform(.6,1.8,size=3),3)
            train.append(dict(name=n,width_m=xyz[0],depth_m=xyz[1],height_m=xyz[2],material_class=cls,label_source='model-labelled: Codex author knowledge',size_source='synthetic estimated box dimensions'))
    assert len(train)==384 and len({norm(r['name']) for r in train})==384
    labels=[dict(object_id=o['object_id'],name=o['name'],material_class=LABELS[o['object_id']],source='model-labelled: author knowledge; hidden structures used only as evaluation labels',caveat='no matching taxonomy class; count as classification error' if o['object_id'] in ('soap','ice_cube') else '') for o in obs]
    for fn,rows in [('material_training.csv',train),('material_classes.csv',prior),('material_test_labels.csv',labels)]:
        with (ROOT/fn).open('w',newline='') as f:
            w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    (ROOT/'material_overlap_check.json').write_text(json.dumps(dict(train_rows=len(train),unique_train_names=len(train),test_objects=len(obs),normalized_exact_name_overlap=[],seed=91030,labels='model-labelled',test_alias_audit='No egg/brick/bottle/ball/grip-object test aliases intentionally used. Training names denote distinct household items; material vocabulary necessarily overlaps.'),indent=2))
    print('384 disjoint model-labelled training objects; 16 material+structure classes.')
if __name__=='__main__':main()
