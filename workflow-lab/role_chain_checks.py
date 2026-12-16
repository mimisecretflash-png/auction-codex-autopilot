"""Independent deterministic assertions for the isolated ten-role card."""
import json, sqlite3
from html.parser import HTMLParser
from pilot_checks import sha

class CardParser(HTMLParser):
    allowed={"html","head","meta","title","body","main","h1","p","span","div"}
    void={"meta"}
    def __init__(self, labels):
        super().__init__(convert_charrefs=True)
        self.labels=labels;self.stack=[];self.text={};self.heading=[];self.current=None
        self.doctype=0;self.root_count=0;self.h1_count=0
    def handle_decl(self,decl):
        if decl.lower()!="doctype html" or self.doctype or self.root_count:
            raise ValueError("Invalid or repeated doctype")
        self.doctype+=1
    def unknown_decl(self,data):
        raise ValueError("Unknown declaration")
    def handle_pi(self,data):
        raise ValueError("Processing instruction")
    def handle_starttag(self,tag,attrs):
        if self.current is not None:
            raise ValueError("Nested element in language paragraph")
        if len(attrs)!=len({k for k,v in attrs}):
            raise ValueError("Duplicate attribute")
        attrs=dict(attrs)
        if tag not in self.allowed or set(attrs)-({"lang"} if tag in {"html","p"} else {"charset"} if tag=="meta" else set()):
            raise ValueError("Unsafe HTML")
        if not self.stack:
            if tag!="html" or self.root_count or self.doctype!=1:
                raise ValueError("Invalid document root or missing doctype")
            self.root_count+=1
        elif tag=="html":
            raise ValueError("Nested HTML root")
        if tag=="p":
            lang=attrs.get("lang")
            if lang not in self.labels or lang in self.text:
                raise ValueError("Language paragraph mismatch")
            self.text[lang]="";self.current=lang
        if tag=="h1":self.h1_count+=1
        if tag not in self.void:self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack.pop()!=tag:raise ValueError("Unbalanced HTML")
        if tag=="p":self.current=None
    def handle_data(self,text):
        if not self.stack and text.strip():raise ValueError("Text outside root")
        if self.current is not None:self.text[self.current]+=text
        if self.stack and self.stack[-1]=="h1":self.heading.append(text)
    def handle_startendtag(self,tag,attrs):
        if tag not in self.void:raise ValueError("Unexpected self-close")
        self.handle_starttag(tag,attrs)

def verify_artifacts(target,names,labels,data,schema,deploy):
    checks={}
    def require(name,condition):
        if condition is not True:raise ValueError(name+" failed")
        checks[name]=True
    require("artifact_whitelist",sorted(x.name for x in target.iterdir())==names
            and all(x.is_file() and not x.is_symlink() for x in target.iterdir()))
    h=CardParser(labels)
    try:
        h.feed((target/"index.html").read_text(encoding="utf-8"));h.close()
        require("offline_html",not h.stack and h.doctype==1 and h.root_count==1)
    except ValueError as exc:
        raise ValueError("offline_html: "+str(exc)) from exc
    require("three_languages",h.text==labels and h.h1_count==1 and "".join(h.heading)=="Status")
    try:
        d=json.loads((target/"data.json").read_text(encoding="utf-8"))
        s=json.loads((target/"schema.json").read_text(encoding="utf-8"))
        q=json.loads((target/"deployment.json").read_text(encoding="utf-8"))
        require("api_contract",d==data and s==schema and q==deploy)
    except (ValueError,TypeError) as exc:
        raise ValueError("api_contract: "+str(exc)) from exc
    with sqlite3.connect(":memory:") as con:
        con.execute("CREATE TABLE status_card (id INTEGER PRIMARY KEY, status TEXT NOT NULL, version INTEGER NOT NULL)")
        con.execute("INSERT INTO status_card VALUES (?,?,?)",(d["id"],d["status"],d["version"]))
        require("sqlite_roundtrip",con.execute("SELECT id,status,version FROM status_card").fetchone()==(1,"READY",1))
    return {n:sha(target/n) for n in names},checks

def require_verdict(name,value,expected):
    if not isinstance(value,dict) or value.get("verdict")!="PASS" or value!=expected:
        raise ValueError(name+" verdict rejected")
    return True
