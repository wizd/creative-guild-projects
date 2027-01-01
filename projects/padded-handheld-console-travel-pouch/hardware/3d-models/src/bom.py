"""Budget, small retail cuts per size. No live procurement."""
import csv,json,math
from pathlib import Path
from decimal import Decimal
m=json.loads(Path('patterns/pattern_manifest.json').read_text());summary=[]
with open('BOM.csv','w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow('item,spec,qty,unit,unit_price_cny,subtotal_cny,source_note'.split(','))
    for k,p in m['parameters'].items():
        total=Decimal(0);usage=m['material_consumption'][k]
        def add(name,spec,q,u,price,note):
            global total
            sub=Decimal(str(q))*Decimal(str(price));total+=sub;writer.writerow([k+' | '+name,spec,q,u,'%.2f'%price,'%.2f'%sub,note+' · 估算'])
        for key,name,spec,price in [('nylon','防泼尼龙','210D 140 gsm | A B E F',26),('fleece','超细摇粒绒','短绒 190 gsm | C E F H K',29),('loft8','聚酯铺棉','8 mm 240 gsm | D ×2',18)]:
            run=usage[key]['roll_run_m'];qty=math.ceil((run+.05)*10)/10;add(name,f'{spec} | 幅宽160 cm | 排长{run:.3f} m',qty,'m',price,'国内布行/淘宝按分米剪售')
        add('高弹网布','四向弹 180 gsm | 20×20 cm | G',1,'片',2.8,'淘宝辅料小样')
        add('隔板芯','2 mm 软聚酯毡 300 gsm | 350×200 mm | I',1,'片',3.2,'国内手工材料店')
        add('弹力织带','22 mm 宽低张力防散边 | J 136 mm',.5,'m',3.6,'淘宝松紧带零剪')
        add('斜纹补强布','240 gsm 100×150 mm | L T',1,'片',1.2,'箱包布行余料')
        add('尼龙织带','20 mm 宽约16 g/m | N 68 + Q 380 mm',.5,'m',4,'国内箱包辅料零剪')
        add('反装尼龙拉链','5号软链 露宽8 mm | 毛长 %.1f mm'%p['zip_cut_mm'],1,'m',5.8,'1688同类箱包链带散剪')
        add('双向拉头','5号反装对头配套 含软拉绳',2,'个',1.8,'国内箱包辅料散买')
        add('D型扣','内宽20 mm 圆边闭口',1,'个',1.5,'国内五金零售')
        add('旋转钩','尾孔20 mm 与D扣配套',1,'个',3.8,'国内五金零售')
        add('包边带','24 mm 软斜纹 | 两圈壳缝+隔板约 %.1f mm'%p['binding_24mm_mm'],math.ceil((p['binding_24mm_mm']+300)/500)/2,'m',1.8,'淘宝包边条')
        add('折叠弹力包带','18 mm 对折 | 网兜口',.5,'m',3.2,'淘宝辅料')
        add('涤纶线','Tex 35–40 同色 100 m 小卷含打枣',1,'卷',3.5,'缝纫用品店')
        summary.append([k,str(total),round(sum(x['mass_g'] for x in usage.values()),2)])
print(summary)
