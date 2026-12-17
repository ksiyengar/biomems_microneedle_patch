# The source package carries linked video thumbnails, embedded fonts, theme data and original master layouts.
# Restore all of them unchanged after PowerPoint serialization. All revised slide content comes from Artifact Tool.
from lxml import etree as E
import zipfile,glob,re,posixpath,sys
from pathlib import Path
src=zipfile.ZipFile(glob.glob('source/*.pptx')[0]); edit=zipfile.ZipFile('edited.pptx')
parts={f:src.read(f) for f in src.namelist()}
def get(z,k):return E.fromstring(z.read(k))
def put(k,el):parts[k]=E.tostring(el,xml_declaration=True,encoding='UTF-8',standalone=True)
ch=[6,*range(9,21),22,27,28,29]
ct=get(src,'[Content_Types].xml')
for i in range(1,30):
 file='ppt/slides/slide%d.xml'%i; rel='ppt/slides/_rels/slide%d.xml.rels'%i
 root=get(src,file); tree=root.find('.//{*}spTree')
 if i in (2,4,7,8):
  boxes=tree.findall('{*}sp')
  eboxes=get(edit,file).find('.//{*}spTree').findall('{*}sp')
  for j in {2:[4,5,6],4:[2,4,5],7:[2],8:[3,4,5]}[i]:
   elem=eboxes[j];elem.find('.//{*}cNvPr').set('id',boxes[j].find('.//{*}cNvPr').get('id'))
   tree.replace(boxes[j],elem)
  boxes[-1].find('.//{*}t').text=str(i);put(file,root);continue
 if i not in ch:
  if i>5 and i not in [21,23,26]:
   box=list(tree)[-1];nums=box.findall('.//{*}t')
   if len(nums)==1 and nums[0].text.isdigit():nums[0].text=str(i);put(file,root)
  continue
 rev=get(edit,file); new=rev.find('.//{*}spTree')
 assert list(new)[2].tag.endswith('pic'),i
 footer=tree.find('{*}pic')
 for item in list(tree)[2:]:
  if item is not footer:tree.remove(item)
 for item in list(new)[3:]:tree.append(item)
 er=get(edit,rel);rr=get(src,rel)
 for old in list(rr):
  if old.get('Type').endswith('image') and not old.get('Target').endswith('image9.png'):rr.remove(old)
 for v in er:
  if v.get('Type').endswith('/chart'):
   target=v.get('Target');target=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('ppt/slides',target))
   newpath='ppt/charts/'+posixpath.basename(target);parts[newpath]=edit.read(target)
   v.set('Target','../charts/'+posixpath.basename(target));rr.append(v)
   E.SubElement(ct,ct.tag.replace('Types','Override'),PartName='/'+newpath,ContentType='application/vnd.openxmlformats-officedocument.drawingml.chart+xml')
 put(rel,rr);put(file,root)
 nf='ppt/notesSlides/notesSlide%d.xml'%i
 notes=get(src,nf);rn=get(edit,nf)
 def mainbody(r):return max(r.findall('.//{*}sp/{*}txBody'),key=lambda t:len(''.join(t.itertext())))
 old=mainbody(notes);content=mainbody(rn)
 old.getparent().replace(old,content);put(nf,notes)
put('[Content_Types].xml',ct)
for i in [5,21]:
 for f in ('ppt/slides/slide%d.xml'%i,'ppt/slides/_rels/slide%d.xml.rels'%i):assert parts[f]==src.read(f)
with zipfile.ZipFile('candidate.pptx','w',zipfile.ZIP_DEFLATED) as z:
 for k,v in parts.items():z.writestr(k,v)
