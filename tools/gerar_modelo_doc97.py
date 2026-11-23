"""Gera modelo-solicitacao.doc (Word 97-2003) + mapa de posições dos campos, a partir do modelo .docx.
Cada {{campo}} vira um espaço reservado de tamanho fixo; o CRM escreve o valor por cima (mesmo tamanho),
então a formatação do Word 97 não é tocada."""
import sys, re, zipfile, subprocess, os, json, struct, olefile, shutil

SRC, OUTDIR = sys.argv[1], sys.argv[2]
TAM = {  # tamanho reservado por campo (caracteres)
 'razao':90,'endereco':90,'email':70,'contato':50,'cidade':40,'bairro':40,'motivo':150,'amOutros':60,'amMarca':40,'amQtd':30,
 'tecnico':40,'representante':50,'chamado':20,'artigo':60,'cor':25,'codigo':30,'cnpj':20,'codCli':20,'uf':4,
 'telefone':25,'fax':25,'celular':25,'mtUsados':20,'mtNaoUsados':20,'pcsProd':20,'pcsProb':30,
 'DETALHES':4000,
}
def tam(k):
    if k in TAM: return TAM[k]
    if re.match(r'l\d_lb', k): return 6
    if re.match(r'l\d_', k): return {'nf':12,'mts':12,'estab':10,'qual':8,'pedido':12,'preco':10,'fat':12}[k.split('_',1)[1]]
    if k.startswith(('t_','p_','x')): return 5
    if k.startswith('dt'): return 10
    return 30

z = zipfile.ZipFile(SRC); ents = {i.filename: z.read(i) for i in z.infolist()}; z.close()
xml = ents['word/document.xml'].decode()
# FOTOS: sai do .doc (o texto avisa que as fotos vão em arquivos separados) — o parágrafo vira só DETALHES
m = xml.find('{{FOTOS}}'); a = max(xml.rfind('<w:p>',0,m), xml.rfind('<w:p ',0,m)); b = xml.find('</w:p>',m)+6
xml = xml[:a] + xml[b:]
# parágrafo da descrição: alinhado à esquerda (no .doc as linhas vão no mesmo parágrafo, com quebra de linha)
m = xml.find('{{DETALHES}}'); a = max(xml.rfind('<w:p>',0,m), xml.rfind('<w:p ',0,m))
xml = xml[:a] + xml[a:m].replace('<w:jc w:val="both"/>', '<w:jc w:val="left"/>') + xml[m:]
campos = sorted(set(re.findall(r'\{\{([A-Za-z0-9_]+)\}\}', xml)))
cod = {k: 'K%03d' % i for i, k in enumerate(campos)}
def marca(k):
    s = '~' + cod[k] + '~'
    n = tam(k); assert n >= len(s) or k.startswith(('t_','p_','x')) or re.match(r'l\d_lb',k), k
    return (s + '~'*n)[:n] if n >= len(s) else None
# campos curtos (5-6): marcador curto próprio: letras únicas
curtos = [k for k in campos if tam(k) < 6]
curtos += [k for k in campos if re.match(r'l\d_lb', k)]
mk = {}
for i, k in enumerate(campos):
    n = tam(k)
    if n >= 6: mk[k] = ('~' + cod[k] + '~' + '~'*n)[:n]
    else: mk[k] = ('^' + format(i, '03d') + '^'*n)[:n]   # 5 chars: ^NNN^
for k in campos:
    xml = xml.replace('{{%s}}' % k, mk[k])
ents['word/document.xml'] = xml.encode()
os.makedirs(OUTDIR, exist_ok=True)
tmp = os.path.join(OUTDIR, 'marcado.docx')
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zz:
    for k in ['[Content_Types].xml'] + [k for k in ents if k != '[Content_Types].xml']: zz.writestr(k, ents[k])
subprocess.run(['soffice','--headless','--convert-to','doc:MS Word 97','--outdir',OUTDIR,tmp], check=True, capture_output=True)
doc = os.path.join(OUTDIR, 'marcado.doc')

ole = olefile.OleFileIO(doc)
def stream_map(name):
    sid = ole._find(name); e = ole.direntries[sid]
    assert e.size >= ole.minisectorcutoff, name
    offs = []; s = e.isectStart
    while s not in (olefile.ENDOFCHAIN, olefile.FREESECT) and len(offs)*ole.sectorsize < e.size:
        offs.append((s+1)*ole.sectorsize); s = ole.fat[s]
    return lambda o: offs[o // ole.sectorsize] + o % ole.sectorsize
wd = ole.openstream('WordDocument').read()
flags = struct.unpack_from('<H', wd, 0x0A)[0]
tbl = ole.openstream('1Table' if flags & 0x0200 else '0Table').read()
csw = struct.unpack_from('<H', wd, 32)[0]; p = 34 + csw*2
cslw = struct.unpack_from('<H', wd, p)[0]; p += 2 + cslw*4
p += 2  # cbRgFcLcb
fcClx, lcbClx = struct.unpack_from('<II', wd, p + 33*8)
clx = tbl[fcClx:fcClx+lcbClx]; i = 0
while clx[i] == 1: i += 3 + struct.unpack_from('<H', clx, i+1)[0]
assert clx[i] == 2; lcb = struct.unpack_from('<I', clx, i+1)[0]; plc = clx[i+5:i+5+lcb]
n = (lcb-4)//12; cps = struct.unpack_from('<%dI' % (n+1), plc, 0)
texto = []; pos = []  # por CP: (offset no stream, comprimido)
for j in range(n):
    fc = struct.unpack_from('<I', plc, (n+1)*4 + j*8 + 2)[0]; comp = bool(fc & 0x40000000)
    base = (fc & ~0x40000000)//2 if comp else fc
    for c in range(cps[j+1]-cps[j]):
        if comp: off = base + c; ch = bytes([wd[off]]).decode('cp1252', 'replace')
        else: off = base + 2*c; ch = wd[off:off+2].decode('utf-16le')
        texto.append(ch); pos.append((off, comp))
texto = ''.join(texto)
fmap = stream_map('WordDocument')
raw = bytearray(open(doc,'rb').read())
mapa = {}
for k in campos:
    i = texto.find(mk[k]); assert i >= 0, ('marcador sumiu', k)
    assert texto.find(mk[k], i+1) < 0, ('marcador repetido', k)
    offs = []; enc = None
    for c in range(len(mk[k])):
        off, comp = pos[i+c]; e = 'c' if comp else 'u'; assert enc in (None, e); enc = e
        offs.append(fmap(off))
    # deixa o modelo em branco (espaços)
    for o in offs:
        if enc == 'c': raw[o] = 0x20
        else: raw[o:o+2] = b' \x00'
    # sequências contíguas viram [início, quantidade]
    runs = []
    for o in offs:
        step = 1 if enc == 'c' else 2
        if runs and runs[-1][0] + runs[-1][1]*step == o: runs[-1][1] += 1
        else: runs.append([o, 1])
    mapa[k] = {'e': enc, 'r': runs}
open(os.path.join(OUTDIR, 'modelo-solicitacao.doc'), 'wb').write(raw)
json.dump(mapa, open(os.path.join(OUTDIR, 'modelo-solicitacao.doc.json'), 'w'), separators=(',', ':'))
print(len(campos), 'campos;', 'encodings', {v['e'] for v in mapa.values()}, '; tamanho', len(raw))
