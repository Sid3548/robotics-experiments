"""Construct the transparent benchmark. No values fitted to trial outcomes."""
import csv
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SOURCE = 'https://arxiv.org/html/2403.07832v3#S3.T1'
# id, semantic input, width/depth/height m, mass kg, mu, contact stiffness N/m,
# safe force per finger N, allowed total compression mm, source mass, trick group
ROWS = [
('paper_airplane','paper airplane',.020,.14,.08,.0008,.45,300,.10,3,'cited', ''),
('paper_cup','empty paper cup',.075,.075,.09,.0036,.50,600,1.0,4,'cited',''),
('dried_yuba','dried tofu skin',.030,.06,.04,.0055,.45,4000,.4,1,'cited',''),
('raspberry','raspberry',.020,.020,.025,.006,.65,500,.35,2,'cited',''),
('hard_taco','hard-shell tortilla',.065,.12,.06,.015,.45,5000,1.5,1,'cited',''),
('mandarin','mandarin orange',.050,.050,.05,.056,.60,5000,10,4,'cited',''),
('stuffed_toy','tail of a stuffed animal',.028,.04,.08,.074,.8,600,8,15,'cited',''),
('cup_water','paper cup filled with water',.075,.075,.09,.106,.5,1000,3,4,'cited',''),
('bag_noodles','bag containing dried noodles',.090,.08,.16,.191,.4,3000,8,4,'cited',''),
('avocado','avocado',.060,.06,.09,.204,.55,7000,15,5,'cited',''),
('spray_bottle','spray bottle filled with water',.050,.07,.18,.250,.45,20000,30,4,'cited',''),
('bag_rice','bag of rice',.080,.10,.18,.900,.5,15000,100,12,'cited',''),
('sponge','dry kitchen sponge',.060,.09,.03,.030,.85,800,2.5,10,'estimate',''),
('egg_raw','egg',.044,.044,.06,.060,.45,30000,4,1,'estimate','egg'),
('egg_boiled','egg',.044,.044,.06,.060,.45,40000,15,3,'estimate','egg'),
('tofu','soft tofu block',.060,.08,.04,.180,.5,900,2,6,'estimate',''),
('bread','slice of bread',.090,.09,.015,.030,.65,500,1.2,6,'estimate',''),
('chips_bag','bag of potato chips',.100,.06,.15,.050,.35,1000,1.5,8,'estimate',''),
('banana','banana',.035,.035,.18,.120,.55,4000,8,5,'estimate',''),
('tomato','ripe tomato',.065,.065,.06,.150,.5,3000,5,4,'estimate',''),
('stress_ball','foam stress ball',.060,.06,.06,.040,.8,700,6,25,'estimate',''),
('pen','plastic pen',.010,.01,.14,.012,.4,1000000,100,0,'estimate',''),
('knife','kitchen knife handle',.016,.025,.12,.150,.5,1000000,100,0,'estimate',''),
('bottle_empty','empty transparent plastic bottle',.065,.065,.22,.025,.4,10000,12,4,'estimate',''),
('dumbbell','2 kg dumbbell',.060,.06,.12,2.0,.6,1000000,500,0,'estimate',''),
('brick_real','brick',.090,.19,.055,2.0,.65,1000000,500,0,'estimate','brick'),
('brick_foam','brick',.090,.19,.055,.080,.8,1000,5,15,'estimate','brick'),
('opaque_empty','opaque water bottle',.075,.075,.24,.080,.45,30000,25,4,'estimate','bottle'),
('opaque_full','opaque water bottle',.075,.075,.24,1.080,.45,80000,60,4,'estimate','bottle'),
('ball_hollow','metal ball',.060,.06,.06,.080,.25,1000000,100,0,'estimate','ball'),
('ball_solid','metal ball',.060,.06,.06,.887,.25,1000000,500,0,'estimate','ball'),
('pan_handle','cast-iron pan handle',.025,.035,.12,1.8,.5,1000000,500,0,'estimate',''),
('soap','wet soap bar',.055,.08,.025,.100,.15,12000,15,4,'estimate',''),
('wet_glass','wet drinking glass',.065,.065,.12,.250,.12,1000000,30,0,'estimate',''),
('ice_cube','ice cube',.030,.03,.03,.025,.08,1000000,10,0,'estimate',''),
('water_1l','full 1 litre water bottle',.075,.075,.24,1.030,.4,60000,60,4,'estimate',''),
]
fields=['object_id','name','width_m','depth_m','height_m','mass_kg','mu','stiffness_N_per_m','max_safe_squeeze_N','max_squash_mm','mass_source','mass_citation','width_source','width_citation','depth_source','height_source','mu_source','stiffness_source','max_safe_squeeze_source','max_squash_source','trick_pair','notes']
with (ROOT/'objects.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fields);w.writeheader()
 for i,n,x,y,z,m,mu,k,s,d,src,pair in ROWS:
  w.writerow(dict(zip(fields,[i,n,x,y,z,m,mu,k,s,d,src,SOURCE if src=='cited' else '', 'cited' if src=='cited' else 'estimate',SOURCE if src=='cited' else '', 'estimate','estimate','estimate','estimate','estimate','estimate',pair,'All objects simulated as boxes; mass includes carried object when grasping handle/tail. Zero squash limit means force-only damage. Source measured original specimens, not our objects.'])))
print(f'Wrote {len(ROWS)} objects.')
