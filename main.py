import requests, time, threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock

def market(e,mtid,sov=None):
    for m in e.get("MA",[]):
        if m.get("MTID")==mtid and (sov is None or m.get("SOV")==sov):
            return {o["N"]:o["O"] for o in m.get("OCA",[]) if o["O"]>1}
    return {}
def probs(odds):
    raw={k:1/v for k,v in odds.items()}; s=sum(raw.values())
    return {k:v/s for k,v in raw.items()}
def coupon(title,sel):
    total=1; prob=1; lines=[f"\n[b]{title}[/b]"]
    for p,odd,e,name in sel:
        total*=odd; prob*=p
        lines.append(f"{e['T']} {e['HN']} - {e['AN']}\n -> {name} {odd:.2f} (%{p*100:.0f})")
    lines.append(f"Toplam Oran: {total:.2f} Tutma: %{prob*100:.1f}")
    return "\n".join(lines)
def run_bot():
    data=requests.get("https://cdnbulten.nesine.com/api/bulten/getprebultenfull",headers={"User-Agent":"Mozilla/5.0"},timeout=20).json()
    now=int(time.time()*1000)
    ea=[e for e in data["sg"]["EA"] if e.get("TYPE")==1 and e.get("HN") and e.get("ESD",0)>now]
    ea.sort(key=lambda e:e.get("ESD",0))
    picks_all=[]
    for e in ea:
        ms=market(e,1); ou=market(e,12,2.5); ou15=market(e,20,1.5)
        if len(ms)<3: continue
        pms=probs(ms); opts=[("MS 1",ms[1],pms[1]),("MS 2",ms[3],pms[3])]
        if len(ou)==2:
            p=probs(ou); opts+=[("2.5 Alt",ou[1],p[1]),("2.5 Ust",ou[2],p[2])]
        if len(ou15)==2:
            p=probs(ou15); opts.append(("1.5 Ust",ou15[2],p[2]))
        for name,odd,prob in opts:
            if 1.25<=odd<=2.10: picks_all.append((prob,odd,e,name))
    best={}
    for prob,odd,e,name in sorted(picks_all,key=lambda x:x[0],reverse=True):
        if e['C'] not in best: best[e['C']]=(prob,odd,e,name)
    picks=sorted(best.values(),key=lambda x:x[0],reverse=True)
    out=f"OranAvcisi\nBultende {len(ea)} mac var\n"
    out+=coupon("GUVENLI KUPON",picks[:3])
    out+=coupon("5 ORAN KUPONU",[x for x in picks if x[1]>=1.45][:4])
    return out+"\n\nGaranti degildir. +18"
class OranAvcisi(App):
    def build(self):
        root=BoxLayout(orientation="vertical",padding=10,spacing=10)
        self.label=Label(text="OranAvcisi\nButona bas",markup=True,valign="top",halign="left")
        self.label.bind(size=lambda s,v:setattr(s,"text_size",v))
        scroll=ScrollView(); scroll.add_widget(self.label)
        btn=Button(text="KUPONU CALISTIR",size_hint_y=None,height=60)
        btn.bind(on_press=self.start)
        root.add_widget(scroll); root.add_widget(btn)
        return root
    def start(self,*_):
        self.label.text="Bulten cekiliyor..."
        threading.Thread(target=self.work,daemon=True).start()
    def work(self):
        try: txt=run_bot()
        except Exception as ex: txt=f"Hata: {ex}"
        Clock.schedule_once(lambda dt:setattr(self.label,"text",txt))
if __name__=="__main__":
    OranAvcisi().run()
