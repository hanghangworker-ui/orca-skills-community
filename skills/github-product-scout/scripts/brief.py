"""Printable and phone-friendly linked Chinese briefs. All text comes from reviewed records."""
from pathlib import Path
import re

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as metrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from records import budget, links, money, require

W,H = 580,820
L,R = 34,546
INK,BLUE,FAINT,SOFT = "#15294A","#254AC8","#D5DFEE","#465D7B"
BAND,WHITE,AQUA = "#F0F5FB","#FFFFFF","#027A68"
REG,BOLD = "ScoutText","ScoutBold"
width = metrics.stringWidth


def fonts(plain, bold):
    plain = plain or Path("C:/Windows/Fonts/msyh.ttc")
    bold = bold or (Path("C:/Windows/Fonts/msyhbd.ttc") if plain.name=="msyh.ttc" else plain)
    for name, file in [(REG,plain),(BOLD,bold)]:
        require(file.is_file(), "生成 PDF 需要中文 TrueType 字体，请用 --font 指定")
        metrics.registerFont(TTFont(name,str(file),subfontIndex=0))


def wrap(s, extent, size, font=REG):
    tokens = re.findall(r"[A-Za-z0-9._%+/-]+|.",s)
    result, line = [],""
    for word in tokens:
        parts = [word] if width(word,font,size)<=extent else list(word)
        for part in parts:
            if width(line+part,font,size)>extent and line:
                carry = ""
                if part in "，。！？、：；）》」】,.!?)" or line[-1] in "（《「【(":
                    carry, line = line[-1],line[:-1]
                result.append(line.rstrip())
                line = carry
            line = (line+part).lstrip()
    if line:
        result.append(line.rstrip())
    # Avoid a one-character Chinese last line when a clause boundary is available.
    if (len(result)>1 and width(result[-1],font,size)<extent*0.35
            and re.search(r"[\u3400-\u9fff]",s)):
        prev,last=result[-2:]
        n=s.rfind(prev)
        pair=s[n:].strip() if n>=0 else ""
        for mark in reversed(list(re.finditer(r"[。！？，；、]",prev))):
            left,right=pair[:mark.end()].rstrip(),pair[mark.end():].lstrip()
            if (extent*0.38<=width(left,font,size)<=extent
                    and extent*0.18<=width(right,font,size)<=extent
                    and re.sub(r"\s","",prev+last)==re.sub(r"\s","",left+right)):
                result[-2:]=[left,right]
                break
    return result


class Book:
    def __init__(self, doc):
        self.doc = doc
        self.pages = []
        self.urls = []

    def text(self,x,y,s,size=13,font=REG,color=INK,align="left",url=None):
        w = width(s,font,size)
        x -= w if align=="right" else 0
        require(x>=L-1 and x+w<=R+1 and 10<=y<=H-10,f"文本超出版心 {s[:30]}")
        chars = metrics.getFont(font).face.charWidths
        require(all(ord(ch) in chars for ch in s),f"字体缺字，检查 {s[:38]}")
        self.pages[-1].append(("text",x,y,s,size,font,color,url))
        if url:
            self.urls.append(url)

    def rect(self,x,y,w,h,color,radius=0):
        self.pages[-1].append(("rect",x,y,w,h,color,radius))

    def page(self,heading):
        self.pages.append([])
        self.rect(L,24,9,16,BLUE,1)
        self.rect(L+11,24,7,7,"#FFB53B",1)
        self.rect(L+11,33,7,7,"#6AA0F5",1)
        self.text(L+28,37,heading,12,BOLD)
        self.text(R,37,self.doc["as_of"].replace("-","."),11.4,BOLD,SOFT,"right")
        self.rect(L,54,R-L,.7,FAINT)
        self.rect(L,771,R-L,.7,FAINT)
        self.text(L,794,"初筛资料   /   点击项目或出处查看原文，试做与采购条件另核。",10.8,REG,SOFT)

    def overview(self):
        doc=self.doc
        self.page("开源实物选型     /     项目总览")
        y=96
        for row in wrap(doc["title"],R-L,25,BOLD):
            self.text(L,y,row,25,BOLD)
            y+=33
        y-=4
        for row in wrap(doc.get("intro","按原始编号查阅项目。金额以人民币计，未指定套数的项目只供比较。"),R-L,13.4):
            self.text(L,y,row,13.4,REG,SOFT)
            y+=20
        y+=5
        def header(y):
            if y+32+39>755:
                self.page("开源实物选型     /     项目总览续页")
                y=76
            self.rect(L,y,R-L,32,BLUE,4)
            for x,title in [(44,"编号"),(92,"项目"),(241,"主控或配件"),(408,"套数")]:
                self.text(x,y+21,title,11.5,BOLD,WHITE)
            self.text(535,y+21,"单套材料费",11.5,BOLD,WHITE,"right")
            return y+32
        y=header(y)
        for i,p in enumerate(doc["projects"]):
            cols=[(44,43,p["no"],12.4,BOLD,BLUE,None),
                  (92,140,p["name"],13.3,BOLD,INK,p["commit"]),
                  (241,159,p["controller"],11.9,REG,SOFT,None),
                  (410,41,str(p["units"]) if p["units"] else "-",12,REG,SOFT,None),
                  (535,92,money(p["price"]),12.2,BOLD,INK,None)]
            lines=[wrap(val,sz,fs,ft) for x,sz,val,fs,ft,_,_ in cols]
            h=22+17*max(map(len,lines))
            if y+h>753:
                self.page("开源实物选型     /     项目总览续页")
                y=header(76)
            if i%2:
                self.rect(L,y,R-L,h,BAND)
            for j,((x,_,_,fs,ft,col,url),vals) in enumerate(zip(cols,lines)):
                for k,v in enumerate(vals):
                    self.text(x,y+24+17*k,v,fs,ft,col,"right" if j==4 else "left",url)
            y+=h
        self.rect(L,y,R-L,.7,FAINT)
        totals=wrap(budget(doc["projects"]),R-L-28,14.2,BOLD)
        basis=wrap(doc["basis"],R-L,12.2)
        h=23+21*len(totals)
        if y+h+58+18*len(basis)>758:
            self.page("开源实物选型     /     预算说明")
            y=63
        y+=14
        self.rect(L,y,R-L,h,INK,5)
        for idx,row in enumerate(totals):
            self.text(L+14,y+27+21*idx,row,14.2,BOLD,WHITE)
        y+=h+25
        self.text(L,y,"估算口径",12.5,BOLD,BLUE)
        for row in basis:
            y+=18
            self.text(L,y,row,12.2,REG,SOFT)

    def detail_lines(self,p):
        result=[]
        def add(title,s=None,url=None):
            if s:
                for k,row in enumerate(wrap(s,420,12.4)):
                    result.append((title if k==0 else "",row,url,19))
                result.append(("","",None,5))
        add("可改范围",p["source"])
        add("许可条件",p["rights"])
        add("先测什么",p["test"])
        add("建议玩法",p.get("activity"))
        add("单套依据",p.get("basis"))
        for i,(desc,url) in enumerate(links(p)+[tuple(v) for v in p["evidence"]]):
            add("查阅依据" if i==0 else "",desc,url)
        if not p["licenses"]:
            add("查阅依据","未列许可原文，商用与再分发待核。")
        return result

    def details(self):
        y=9999
        for p in self.doc["projects"]:
            rows=self.detail_lines(p)
            names=wrap(p["name"],313,18.5,BOLD)
            costs=wrap(money(p["price"])+" / 套",140,13.2,BOLD)
            url=wrap(p["url"],394,11.2)
            cap=max(len(names)*25,len(costs)*20)
            lead=cap+17*len(url)+43
            required=lead+sum(r[-1] for r in rows)
            if y+required>754:
                self.page("开源实物选型     /     逐项核对")
                y=77
            else:
                self.rect(L,y-13,R-L,1,FAINT)
            while rows:
                start=y
                self.text(L,y+20,p["no"],14.5,BOLD,BLUE)
                for j,row in enumerate(names):
                    self.text(L+51,y+20+j*25,row,18.5,BOLD)
                for j,row in enumerate(costs):
                    self.text(R,y+20+j*20,row,13.2,BOLD,AQUA,"right")
                y+=cap+17
                self.text(R,y,"版本 "+p["rev"][:8],10.8,BOLD,SOFT,"right",p["commit"])
                for row in url:
                    self.text(L,y,row,11.2,REG,BLUE,"left",p["url"])
                    y+=17
                self.rect(L,y-3,R-L,.6,FAINT)
                y+=17
                while rows and y+rows[0][3]<=757:
                    title,line,target,space=rows.pop(0)
                    if title:
                        self.text(L,y,title,11.8,BOLD,SOFT)
                    if line:
                        self.text(L+83,y,line,12.4,REG,BLUE if target else INK,"left",target)
                    y+=space
                if rows:
                    require(y>start+lead,"单页内容过长，请拆分")
                    self.page("开源实物选型     /     单项续页")
                    y=77
            y+=40

    def save(self,path):
        pdf=canvas.Canvas(str(path),pagesize=(W,H),pageCompression=1,invariant=1)
        pdf.setTitle(self.doc["title"])
        pdf.setAuthor("开源实物选型")
        for i,ops in enumerate(self.pages):
            for op in ops:
                if op[0]=="rect":
                    _,x,y,w,h,col,r=op
                    pdf.setFillColor(HexColor(col))
                    pdf.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)
                else:
                    _,x,y,s,size,font,col,url=op
                    pdf.setFont(font,size)
                    pdf.setFillColor(HexColor(col))
                    pdf.drawString(x,H-y,s)
                    if url:
                        pdf.linkURL(url,(x-1,H-y-3,x+width(s,font,size)+1,H-y+size+2),
                                    relative=0,thickness=0)
            pdf.setFillColor(HexColor(SOFT))
            pdf.setFont(BOLD,10.8)
            pdf.drawRightString(R,H-794,f"{i+1:02d}   /   {len(self.pages):02d}")
            pdf.showPage()
        pdf.save()


def render(doc,path,font=None,bold=None):
    fonts(font,bold)
    book=Book(doc)
    book.overview()
    book.details()
    book.save(path)
    print(f"PDF 共 {len(book.pages)} 页，写入 {len(book.urls)} 个可点击区域。")
