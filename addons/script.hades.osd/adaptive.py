"""Conservative runtime OSD adapter. Only modifies reachable native control lists."""
import base64, copy, difflib, re
from pathlib import Path
import xml.etree.ElementTree as ET
from native_patch import digest, read, safe_path

CALL='RunScript(script.hades.osd,menu'
VISIBLE='Window.IsVisible(VideoOSD) + Player.HasVideo + !VideoPlayer.HasMenu + System.AddonIsEnabled(script.hades.osd)'
ICON='hades_osd_122.png'
FOCUS='hades_osd_122_focus.png'
SETTINGS=re.compile(r'ActivateWindow\(\s*osd(audio|video|subtitle)settings\s*\)',re.I)
VISUAL={'width','height','font','align','aligny','textoffsetx','textoffsety','textcolor','focusedcolor','disabledcolor','shadowcolor','texturefocus','texturenofocus','label','scroll','aspectratio','textwidth','alttexturefocus','alttexturenofocus','radiowidth','radioheight','pulseonselect','textureradioonfocus','textureradioonnofocus','textureradioofffocus','textureradiooffnofocus','textureradioondisabled','textureradiooffdisabled'}
def parse(b):
    return ET.fromstring(b,parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
def spec(old,new):
    a=old.decode('utf-8-sig').splitlines(keepends=True)
    b=new.decode('utf-8').splitlines(keepends=True)
    # native_patch consumes UTF-8 bytes including BOM if present.
    if old.startswith(b'\xef\xbb\xbf'):a[0]='\ufeff'+a[0]
    edits=[(i,j,''.join(b[k:l])) for op,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
    return {'before':digest(old),'after':digest(new),'edits':edits}
def serialize(r):
    return ET.tostring(r,encoding='utf-8',xml_declaration=True)
def child(e,tag,t=None,**attrs):
    x=ET.SubElement(e,tag,attrs);x.text=t;return x
def finish(b,cid):
    b.set('id',str(cid));child(b,'description','Hades Native OSD')
    child(b,'onclick',CALL+','+str(cid)+')')
    child(b,'visible',VISIBLE)
    return b
def iconbutton(cid,w,h,template=None):
    b=ET.Element('control',{'type':'button'})
    child(b,'width',str(w));child(b,'height',str(h));child(b,'label');child(b,'font')
    for tag,img in [('texturefocus',FOCUS),('texturenofocus',ICON)]:
        t=template.find(tag) if template is not None else None
        attrs={}
        if t is not None and t.get('colordiffuse'):attrs['colordiffuse']=t.get('colordiffuse')
        child(b,tag,img,**attrs)
    child(b,'aspectratio','keep')
    return finish(b,cid)
def refs(node):
    for e in node.iter('include'):
        if e.get('file') or e.get('name'):continue
        n=e.get('content') or (e.text or '').strip()
        if n:yield n
def all_xml(folder):
    files={}
    for p in sorted(folder.rglob('*.xml')):
        if p.is_symlink() or p.stat().st_size>8*1024*1024:continue
        rel=p.relative_to(folder).as_posix()
        try:safe_path(folder,rel)
        except ValueError:continue
        b=p.read_bytes()
        try:r=parse(b)
        except (ET.ParseError,UnicodeError):continue
        files[rel]=(b,r)
    return files
def reachable(files):
    # Traversal begins at VideoOSD and follows only include names it actually uses.
    names={}
    for f,(_,r) in files.items():
        if r.tag!='includes':continue
        for e in r.findall('include'):
            n=e.get('name')
            if n:
                if n in names:names[n]=None
                else:names[n]=(f,e)
    v=next((x for x in files if x.lower()=='videoosd.xml'),None)
    if not v:raise ValueError('Brak VideoOSD.xml')
    todo=[(v,files[v][1])];seen=set()
    while todo:
        f,e=todo.pop(0)
        if id(e) in seen:continue
        seen.add(id(e));yield f,e
        for name in refs(e):
            if names.get(name):todo.append(names[name])
def numeric(s):
    try:
        n=int(s)
        return n if 12<=n<=4000 else None
    except (ValueError,TypeError):return None
def pure_style(name,files):
    # Only visual, literal includes; no hidden actions or conditions.
    found=[e for _,r in files.values() for e in r.findall('include') if e.get('name')==name]
    if len(found)!=1:return False
    return all(x.tag in VISUAL for x in list(found[0]))
def generic_button(c,cid,orientation,files):
    # Real text menu rows should keep the native fonts/background. Icon rows
    # use a new original icon instead of an unknown icon-font codepoint.
    w,h=numeric(c.findtext('width')),numeric(c.findtext('height'))
    font=c.findtext('font') or ''
    label=c.findtext('label') or ''
    incs=c.findall('include')
    for i in incs:
        name=(i.text or '').strip()
        if name and pure_style(name,files):
            style=next(e for _,r in files.values() for e in r.findall('include') if e.get('name')==name)
            w=w or numeric(style.findtext('width'));h=h or numeric(style.findtext('height'))
    textrow=(orientation=='vertical' and bool(label) and (not font or 'icon' not in font.lower()))
    if textrow:
        incs=c.findall('include')
        if incs and not all((i.text or '').strip() and pure_style(i.text.strip(),files) for i in incs):return None
        if not (w and h) and not incs:return None
        b=ET.Element('control',{'type':'button'})
        for t in c:
            if t.tag in VISUAL and t.tag not in ('label','scroll') or t.tag=='include':
                b.append(copy.deepcopy(t))
        child(b,'label','Hades');child(b,'scroll','false')
        return finish(b,cid)
    if not(w and h) or not 24<=w<=220 or not 24<=h<=220:return None
    # If coordinates are nonzero, a grouplist with usecontrolcoords can use
    # the same offset. Preserve only harmless horizontal spacing.
    b=iconbutton(cid,w,h,c)
    if numeric(c.findtext('left')) and int(c.findtext('left'))<=w:
        child(b,'left',c.findtext('left'))
    return b
def amber(files,cid):
    f='Includes_FullScreen.xml'
    if f not in files:return []
    r=files[f][1]
    result=[]
    definitions={e.get('name'):e for e in r.findall('include')}
    for name in ('ButtonGroup2Standard','ButtonGroup2Compact'):
        group=definitions.get(name)
        if group is None or group.find("control[@id='659']") is None or group.find("control[@id='656']") is None: return []
        if any(CALL in (x.text or '') for x in group.iter('onclick')):return []
        if name.endswith('Standard'):
            b=ET.Element('control',{'type':'radiobutton'})
            child(b,'width','48');child(b,'height','64');child(b,'radiowidth','48');child(b,'radioheight','48')
            child(b,'radioposx','0.1');child(b,'radioposy','8');child(b,'font');child(b,'label')
            child(b,'texturefocus','img/WhiteRoundedST2.png',border='4',colordiffuse='$VAR[HighlightColor]')
            child(b,'texturenofocus')
            for tag in ('textureradioonfocus','textureradioofffocus'):
                child(b,tag,FOCUS,colordiffuse='$VAR[FocusedTextColor]')
            for tag in ('textureradioonnofocus','textureradiooffnofocus'):child(b,tag,FOCUS)
            finish(b,cid)
        else:
            b=iconbutton(cid,48,48,group.find("control[@id='659']"));child(b,'top','8')
        group.append(b);result.append(f);cid+=1
    # Compact group2 video layouts only: ensure even a 3D episode fits
    # 440 pixels. Music OSD remains unchanged.
    osd=definitions.get('OSDControls')
    if osd is None:return []
    g=osd.find(".//control[@id='101']")
    if g is None or g.findtext('orientation')!='horizontal':return []
    compact=next((i for i in g.findall('include') if i.text=='Group2CompactLayout'),None)
    if compact is None:return []
    compact.set('condition','Skin.HasSetting(AlternateOSDHighlight) + !Window.IsVisible(VideoOSD)')
    if 'Group2HadesCompactLayout' in definitions:return []
    extra=child(r,'include',name='Group2HadesCompactLayout')
    child(extra,'itemgap','4');child(extra,'usecontrolcoords','true')
    g.insert(list(g).index(compact)+1,ET.Element('include',{'condition':'Skin.HasSetting(AlternateOSDHighlight) + Window.IsVisible(VideoOSD)'}))
    g[list(g).index(compact)+1].text='Group2HadesCompactLayout'
    return list(set(result))
def arctic_mod(files,ids):
    name='Includes_OSD.xml'
    if name not in files:return []
    r=files[name][1]
    for layout,gid in (('OSD1','102'),('OSD2','102'),('OSD3','101')):
        block=r.find("./include[@name='%s']"%layout)
        if block is None:return []
        g=block.find(".//control[@type='grouplist'][@id='%s']"%gid)
        if g is None or g.findtext('orientation')!='horizontal':return []
        if not any((i.text or '').startswith('OSDVideosRight') for i in g.findall('include')):return []
        b=iconbutton(next(ids),48,48)
        b.find('texturefocus').set('colordiffuse','$VAR[ColorHighlight]')
        b.find('texturenofocus').set('colordiffuse','Dark1' if layout=='OSD3' else '$VAR[OSDPanelWhite30]')
        child(b,'include','DefOSDUpDown');g.append(b)
        if layout!='OSD3':
            left=block.find(".//control[@type='grouplist'][@id='100']")
            if left is not None:
                for n in left.findall('onleft'):left.remove(n)
                child(left,'onleft','102')
    return [name]

def xperience(files,ids):
    f='VideoOSD.xml'
    if f not in files:return []
    r=files[f][1]
    for group in r.iter('control'):
        if group.get('type')!='group' or group.findtext('posx')!='385':continue
        c=group.find("control[@id='7']")
        if c is None or c.findtext('posx')!='150' or c.findtext('onright')!='1':continue
        if [x.get('id') for x in group.findall('control')]!=['11','12','7']:continue
        cid=next(ids);b=iconbutton(cid,75,75)
        child(b,'posx','225');child(b,'posy','12');child(b,'onup','Close');child(b,'ondown','Close')
        child(b,'onleft','7');child(b,'onright','1')
        c.insert(list(c).index(c.find('onright')),ET.Element('onright',{'condition':'Control.IsVisible(%d)'%cid}))
        c[list(c).index(c.find('onright'))].text=str(cid)
        for t in r.iter('control'):
            if t.get('id')=='1' and t.findtext('onleft')=='7':
                old=t.find('onleft');n=ET.Element('onleft',{'condition':'Control.IsVisible(%d)'%cid});n.text=str(cid);t.insert(list(t).index(old),n)
        group.append(b);return [f]
    return []

def copacetic(files,ids):
    f='Content_OSD.xml';v='VideoOSD.xml'
    if f not in files or v not in files or 'Templates_OSD.xml' not in files:return []
    r=files[f][1];window=files[v][1]
    g=r.find("./include[@name='videoosd_Bottom_Row_Content']")
    t=files['Templates_OSD.xml'][1].find("./include[@name='OSD_Template']")
    if g is None or t is None or len(g.findall('control'))!=7 or g.find("control[@id='14']") is None:return []
    inc=window.find(".//include[@content='OSD_Template']")
    if inc is None or inc.find("param[@name='width']") is not None:return []
    if t.find("param[@name='width']").get('default')!='420':return []
    row=files['Templates_OSD.xml'][1].find("./include[@name='OSD_Row']")
    if row is None or row.find('.//control').findtext('height')!='60':return []
    child(inc,'param',name='width',value='480')
    b=iconbutton(next(ids),60,60);child(b,'onup','7')
    child(b,'ondown','3020',condition='!VideoPlayer.Content(livetv)')
    child(b,'ondown','60',condition='VideoPlayer.Content(livetv)')
    child(b,'onfocus','SetProperty(VideoOSD_Controls,Hades,videoosd)')
    g.append(b);return [f,v]

def estuary(files,ids):
    f='VideoOSD.xml'
    if f not in files:return []
    r=files[f][1]
    g=r.find(".//control[@type='grouplist'][@id='202']")
    if g is None or g.findtext('orientation')!='horizontal':return []
    c=g.find("control[@id='70048']")
    if c is None or c.find("include[@content='OSDButton']") is None:return []
    b=ET.Element('control',{'type':'radiobutton'})
    inc=child(b,'include',content='OSDButton');child(inc,'param',name='texture',value=FOCUS)
    finish(b,next(ids));g.append(b);return [f]

def build(root,assets):
    manifest=parse((root/'addon.xml').read_bytes())
    folders={e.get('folder') for e in manifest.findall("./extension[@point='xbmc.gui.skin']/res") if e.get('folder')}
    if not folders:raise ValueError('Brak katalogu rozdzielczości skóry')
    # Existing manual/native Hades button? Never add duplicates.
    trees={}
    occupied=set()
    for folder in folders:
        p=safe_path(root,folder)
        if not p.is_dir():continue
        files=all_xml(p)
        for _,r in files.values():
            occupied.update(int(c.get('id')) for c in r.iter('control') if (c.get('id') or '').isdigit())
        trees[folder]=files
    ids=iter(i for i in range(28703,28800) if i not in occupied)
    changed={};already=False
    for folder,files in sorted(trees.items()):
        if not any(n.lower()=='videoosd.xml' for n in files):continue
        nodes=list(reachable(files))
        if manifest.get('id')=='skin.copacetic' and 'Content_OSD.xml' in files:
            dynamic=files['Content_OSD.xml'][1].find("./include[@name='videoosd_Bottom_Row_Content']")
            if dynamic is not None:nodes.append(('Content_OSD.xml',dynamic))
        if any(CALL in (x.text or '') or 'hadesplayerinfo' in (x.text or '').lower() for _,r in nodes for x in r.iter('onclick')):
            already=True;continue
        specific={'skin.arctic.zephyr.mod':arctic_mod,'skin.xperience1080':xperience,'skin.copacetic':copacetic,'skin.estuary':estuary}
        if manifest.get('id') in specific:
            names=specific[manifest.get('id')](files,ids)
            if not names:raise ValueError('Nieznana wersja układu '+manifest.get('id'))
            for name in names:changed[folder+'/'+name]=spec(files[name][0],serialize(files[name][1]))
            continue
        if manifest.get('id')=='skin.amber':
            a,b=next(ids),next(ids)
            if b!=a+1:raise ValueError('Brak sąsiednich wolnych identyfikatorów Amber')
            names=amber(files,a)
            if not names:raise ValueError('Nieznany układ Amber')
            for name in names:changed[folder+'/'+name]=spec(files[name][0],serialize(files[name][1]))
            continue
        groups=[]
        for f,node in nodes:
            for g in node.iter('control'):
                if g.get('type')!='grouplist' or any(g is x[1] for x in groups):continue
                matches=[c for c in g.findall('control') if c.get('type') in ('button','togglebutton','radiobutton') and any(SETTINGS.search(x.text or '') for x in c.findall('onclick'))]
                actions={m.group(1).lower() for c in matches for x in c.findall('onclick') for m in SETTINGS.finditer(x.text or '')}
                if len(actions)<2:continue
                groups.append((f,g,matches))
        touched=set()
        seen_lists=set()
        for f,node in nodes:
            for g in node.iter('control'):
                if id(g) in seen_lists or g.get('type') not in ('list','panel','fixedlist','wraplist'):continue
                content=g.find('content')
                if content is None:continue
                items=content.findall('item')
                matches=[c for c in items if any(SETTINGS.search(x.text or '') for x in c.findall('onclick'))]
                actions={m.group(1).lower() for c in matches for x in c.findall('onclick') for m in SETTINGS.finditer(x.text or '')}
                if len(actions)<2:continue
                seen_lists.add(id(g))
                b=ET.Element('item',{'id':str(max([int(c.get('id')) for c in items if (c.get('id') or '').isdigit()]+[0])+1)})
                child(b,'label','Hades')
                # Keep the existing settings glyph used by this skin's own itemlayout.
                glyph=matches[0].find("property[@name='IconLabel']")
                if glyph is not None:b.append(copy.deepcopy(glyph))
                action=CALL+(','+g.get('id') if (g.get('id') or '').isdigit() else '')+')'
                child(b,'onclick',action);child(b,'visible',VISIBLE)
                content.append(b);touched.add(f)
        if not groups and not touched:raise ValueError('Nie znaleziono bezpiecznej listy przycisków audio/wideo w '+folder)
        for f,g,matches in groups:
            orientation=(g.findtext('orientation') or 'vertical').lower()
            if orientation not in ('vertical','horizontal'):raise ValueError('Nieznana orientacja OSD')
            axis='ondown' if orientation=='vertical' else 'onright'
            # Avoid bypassing a forced focus link at the end of native list.
            controls=g.findall('control')
            if not controls or controls[-1].find(axis) is not None:raise ValueError('Niestandardowa nawigacja OSD')
            cid=next(ids)
            b=next((b for c in reversed(matches) if (b:=generic_button(c,cid,orientation,files)) is not None),None)
            if b is None:raise ValueError('Nieznany styl przycisku OSD')
            g.append(b);touched.add(f)
        for name in touched:changed[folder+'/'+name]=spec(files[name][0],serialize(files[name][1]))
    if not changed:
        if already:return None
        raise ValueError('Nie znaleziono zgodnego OSD')
    if not (root/'media').is_dir():raise ValueError('Brak katalogu media')
    return {'version':manifest.get('version'),'files':changed,'assets':{'media/'+name:base64.b64encode((assets/name).read_bytes()).decode() for name in (ICON,FOCUS)}}
