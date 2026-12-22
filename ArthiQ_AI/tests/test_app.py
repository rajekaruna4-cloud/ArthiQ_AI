import os, sys, io, datetime as dt
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import db, auth, finance as F
from streamlit.testing.v1 import AppTest
def test_all(tmp_path):
    db.PATH=str(tmp_path/"t.db"); db.init()
    assert auth.register("tester","password123") is None
    assert auth.register("tester","password123")
    uid=auth.login("tester","password123"); assert uid and not auth.login("tester","bad")
    csv="date,description,amount,type\n2026-10-01,a,100,expense\n2026-11-01,b,300,expense\n"
    assert F.import_csv(uid,io.StringIO(csv))==2 and F.import_csv(uid,io.StringIO(csv))==0
    assert F.predict(F.frame(uid),dt.date(2026,12,21)).sum()==200
    b=db.run("INSERT INTO bills(uid,name,amount,due) VALUES(?,?,?,?)",(uid,"EB",50,"2026-12-25"))
    F.pay_bill(uid,b); F.pay_bill(uid,b); assert len(F.frame(uid))==3
    db.run("INSERT INTO goals(uid,name,target,saved,deadline) VALUES(?,?,?,?,?)",(uid,"g",1000,0,"2027-03-01"))
    at=AppTest.from_file("../app.py",default_timeout=30); at.session_state["uid"]=uid; at.run()
    for p in at.sidebar.radio[0].options[:-1]:
        at.sidebar.radio[0].set_value(p).run(); assert not at.exception,(p,at.exception)
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[-1]).run(); assert "uid" not in at.session_state

def test_chat(tmp_path,monkeypatch):
    import ai
    db.PATH=str(tmp_path/"c.db"); db.init(); auth.register("chatter","password123")
    at=AppTest.from_file("../app.py",default_timeout=30); at.session_state["uid"]=1; at.run()
    at.sidebar.radio[0].set_value("🤖 AI Assistant").run()
    send=lambda t:(at.text_area[0].input(t), next(b for b in at.button if b.label=="Send").click().run())
    monkeypatch.delenv("GEMINI_API_KEY",raising=False); send("hi"); assert "GEMINI_API_KEY" in at.error[0].value
    monkeypatch.setattr(ai,"ask",lambda c,s=None:"reply to "+c[-1].parts[0].text)
    send("one"); send("two"); assert not at.exception
    assert [r[0] for r in db.run("SELECT text FROM msgs ORDER BY id")]==["one","reply to one","two","reply to two"]
