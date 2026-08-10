import argparse, json
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

def paragraph_links(paragraph):
    links=[]
    rels=paragraph.part.rels
    for hyperlink in paragraph._p.findall(qn('w:hyperlink')):
        rid=hyperlink.get(qn('r:id'))
        text=''.join(node.text or '' for node in hyperlink.findall('.//' + qn('w:t')))
        if rid and rid in rels: links.append({'text':text,'url':rels[rid].target_ref})
    return links

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('input'); ap.add_argument('output'); args=ap.parse_args()
    doc=Document(args.input); data={'paragraphs':[],'tables':[]}
    for i,p in enumerate(doc.paragraphs):
        text=p.text.strip(); links=paragraph_links(p)
        if text or links: data['paragraphs'].append({'index':i,'style':p.style.name if p.style else '', 'text':text,'links':links})
    for ti,table in enumerate(doc.tables):
        rows=[]
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        data['tables'].append({'index':ti,'rows':rows})
    Path(args.output).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'paragraphs':len(data['paragraphs']),'tables':len(data['tables'])},ensure_ascii=False))

if __name__=='__main__': main()
