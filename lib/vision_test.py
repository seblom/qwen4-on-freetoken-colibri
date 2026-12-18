import pathlib
from query_client import image_part


def vision_cases(root,images):
    if images:
        return [('User images',images,'Describe the objects, visible text and scene.',None)]
    path=root/'test-data/images/known.png'
    if not path.exists():
        # PNG RGB without third-party dependencies, known red rectangle on blue field.
        import struct,zlib
        def chunk(name,data): return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
        w=h=256; raw=b''.join(b'\0'+b''.join(b'\xff\0\0' if 64<=x<192 and 64<=y<192 else b'\0\0\xff' for x in range(w)) for y in range(h))
        path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    cases=[('Known PNG',[str(path)],'Name the two colors and the shape in English.',('red','blue')),('Two images',[str(path),str(path)],'How many images are provided? Answer in English.',(('two','2'),))]
    second=path.with_name('known-second.png')
    if second.exists(): cases.append(('Two distinct images',[str(path),str(second)],'Describe the first red square and second green circle separately. Be concise.',('red','blue','green','circle')))
    for suffix in ('jpg','webp'):
        candidate=path.with_suffix('.'+suffix)
        if candidate.exists(): cases.append(('Known '+suffix.upper(),[str(candidate)],'Name the colors and shape in English.',('red','blue')))
    ocr=path.with_name('known-ocr.png')
    if ocr.exists(): cases.append(('Known OCR',[str(ocr)],'Transcribe the text exactly.',('OMEN','5070')))
    return cases


def messages(paths,prompt):
    return [{'role':'user','content':[{'type':'text','text':prompt}]+[image_part(p) for p in paths]}]
