#!/usr/bin/env python3
"""Restore an authorized compact Forge export into a new private folder; never execute content."""
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import stat
import tempfile
import unicodedata
import zipfile

CHUNK = 1024 * 1024
MAX_ENTRY = 64 * CHUNK
MAX_TOTAL = 2 * 1024 * CHUNK
MAX_ASSEMBLY = 4 * 1024 * CHUNK
MAX_MEMBERS = 10000

def path_key(s):
    if not s or len(s)>1024 or '\\' in s or s.startswith('/') or any(unicodedata.category(c) in ('Cc','Cf') for c in s):
        raise ValueError('unsafe path')
    if unicodedata.normalize('NFKC',s)!=s:
        raise ValueError('noncanonical path')
    parts=s.split('/')
    for part in parts:
        if (not part or part in ('.','..') or ':' in part or part.endswith(('.', ' ')) or
            part.casefold().split('.')[0] in {'con','prn','aux','nul',*[f'com{i}' for i in range(1,10)],*[f'lpt{i}' for i in range(1,10)]} or
            part.casefold() in {'.git','.hg','.svn'}):
            raise ValueError('unsafe path component')
    return s.casefold()

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('duplicate JSON key')
        result[k]=v
    return result

def read_json(p):
    if p.stat().st_size > 16*CHUNK: raise ValueError('manifest limit')
    return json.loads(p.read_text(),object_pairs_hook=unique)

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def sha(v):
    return isinstance(v,str) and re.fullmatch(r'[0-9a-f]{64}',v) is not None

def restore(archives, out, assemble=False):
    archives=[Path(a) for a in archives]
    out=Path(out).absolute()
    if not archives or len(archives)>64 or out.exists() or out.is_symlink():
        raise ValueError('provide ZIPs and a nonexistent output folder')
    out.parent.mkdir(parents=True,exist_ok=True)
    seen={}; paths={}; files={}; expected_count=0; total=0
    # Stage privately and keep the final path absent on failure.
    with tempfile.TemporaryDirectory(prefix='.forge-intake-',dir=out.parent) as tmp:
        stage=Path(tmp)/'intake'; stage.mkdir()
        for a in archives:
            if a.is_symlink() or not a.is_file() or a.stat().st_size>MAX_TOTAL: raise ValueError('invalid archive')
            with zipfile.ZipFile(a) as z:
                for item in z.infolist():
                    expected_count+=1
                    if expected_count>MAX_MEMBERS: raise ValueError('member limit')
                    raw=item.filename.rstrip('/') if item.is_dir() else item.filename
                    key=path_key(raw)
                    if raw=='VOID_FORGE' and item.is_dir(): continue
                    if not raw.startswith('VOID_FORGE/'): raise ValueError('unexpected archive root')
                    rel=raw[len('VOID_FORGE/'):]; key=path_key(rel)
                    if key=='forge_restore_receipt.json': raise ValueError('reserved receipt path')
                    segments=rel.split('/')
                    for i in range(1,len(segments)+1):
                        prefix='/'.join(segments[:i]); folded=prefix.casefold()
                        if folded in paths and paths[folded]!=prefix: raise ValueError('case-colliding ancestor')
                        paths[folded]=prefix
                    mode=(item.external_attr>>16)&0o170000
                    if item.flag_bits&1 or mode not in (0,stat.S_IFREG,stat.S_IFDIR): raise ValueError('encrypted or nonregular ZIP member')
                    if key in seen:
                        if item.is_dir() and seen[key]==(rel,True): continue
                        raise ValueError('duplicate or colliding member')
                    seen[key]=(rel,item.is_dir())
                    target=stage/rel
                    if item.is_dir():
                        target.mkdir(parents=True,exist_ok=True); continue
                    if item.file_size>MAX_ENTRY or item.file_size<0: raise ValueError('member size limit')
                    total+=item.file_size
                    if total>MAX_TOTAL: raise ValueError('total limit')
                    target.parent.mkdir(parents=True,exist_ok=True)
                    h=hashlib.sha256(); size=0
                    with z.open(item) as r,target.open('xb') as w:
                        while b:=r.read(CHUNK):
                            size+=len(b)
                            if size>item.file_size: raise ValueError('member size mismatch')
                            h.update(b); w.write(b)
                    if size!=item.file_size: raise ValueError('member size mismatch')
                    files[rel]=h.hexdigest()
        manifest=read_json(stage/'MANIFEST.json')
        if not isinstance(manifest,dict) or not all(sha(v) for v in manifest.values()): raise ValueError('invalid manifest')
        if set(manifest)!=set(files)-{'MANIFEST.json'}: raise ValueError('manifest inventory mismatch')
        if any(files[k]!=v for k,v in manifest.items()): raise ValueError('manifest hash mismatch')
        rebuilt={}
        if assemble:
            index=read_json(stage/'big/index.json')
            if not isinstance(index,dict) or len(index)>100: raise ValueError('invalid assembly index')
            planned=0; targets=set(); used=set()
            for target,info in index.items():
                key=path_key(target)
                if key=='forge_restore_receipt.json': raise ValueError('reserved receipt path')
                segments=target.split('/')
                for i in range(1,len(segments)+1):
                    prefix='/'.join(segments[:i]); folded=prefix.casefold()
                    if folded in paths and paths[folded]!=prefix: raise ValueError('case-colliding assembly ancestor')
                    paths[folded]=prefix
                if key in targets or key in seen: raise ValueError('assembly output collision')
                targets.add(key)
                if not isinstance(info,dict) or not sha(info.get('sha256')) or type(info.get('size')) is not int or not isinstance(info.get('parts'),list): raise ValueError('invalid assembly entry')
                expected=info['size']; planned+=expected
                if expected<0 or planned>MAX_ASSEMBLY or not info['parts'] or len(info['parts'])>1024: raise ValueError('assembly limits')
                dest=stage/target; dest.parent.mkdir(parents=True,exist_ok=True)
                h=hashlib.sha256(); size=0; d=lzma.LZMADecompressor(format=lzma.FORMAT_XZ,memlimit=512*CHUNK)
                with dest.open('xb') as w:
                    for part in info['parts']:
                        path_key(part)
                        rel='big/'+part
                        if '/' in part or rel not in manifest or rel in used: raise ValueError('unverified or repeated part')
                        used.add(rel)
                        with (stage/rel).open('rb') as src:
                            while data:=src.read(CHUNK):
                                if d.eof: raise ValueError('trailing compressed data')
                                while True:
                                    b=d.decompress(data,max_length=CHUNK)
                                    data=b''; size+=len(b)
                                    if size>expected: raise ValueError('assembly size exceeds declaration')
                                    h.update(b); w.write(b)
                                    if d.eof:
                                        if d.unused_data: raise ValueError('trailing compressed data')
                                        break
                                    if d.needs_input: break
                    if not d.eof or size!=expected or h.hexdigest()!=info['sha256']: raise ValueError('assembly integrity failed')
                rebuilt[target]={'bytes':size,'sha256':h.hexdigest()}
        receipt={'status':'PASS_LIMITED','files':len(files),'manifest_entries':len(manifest),'uncompressed_bytes':total,'assembled':rebuilt,'note':'Integrity only; private content, rights and script safety require review. No content executed.'}
        (stage/'FORGE_RESTORE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
        if out.exists() or out.is_symlink(): raise ValueError('output appeared during restore')
        os.rename(stage,out)
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--assemble',action='store_true')
    p.add_argument('archives',nargs='+',type=Path)
    a=p.parse_args()
    try: print(json.dumps(restore(a.archives,a.out,a.assemble),indent=2))
    except (OSError,ValueError,KeyError,TypeError,EOFError,lzma.LZMAError,zipfile.BadZipFile) as e: p.exit(1,'RESTORE HOLD: '+str(e)+'\n')
