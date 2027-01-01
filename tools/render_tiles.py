"""Exact integer tile planning for offline image rendering. No renderer launched."""
import argparse
import json

def plan(width, height, tile_w, tile_h, samples):
    for name,value,limit in (("width",width,16384),("height",height,16384),("tile_w",tile_w,16384),("tile_h",tile_h,16384),("samples",samples,4096)):
        if type(value) is not int or not 1<=value<=limit: raise ValueError(f"{name} must be integer in [1,{limit}]")
    n=((width+tile_w-1)//tile_w)*((height+tile_h-1)//tile_h)
    if n>65536: raise ValueError("tile budget exceeded")
    tiles=[]
    for y in range(0,height,tile_h):
        for x in range(0,width,tile_w):
            w=min(tile_w,width-x); h=min(tile_h,height-y)
            tiles.append({"id":len(tiles),"x":x,"y":y,"width":w,"height":h,"pixel_samples":w*h*samples})
    return {"width":width,"height":height,"samples":samples,"tile_count":n,"total_pixel_samples":width*height*samples,"tiles":tiles}

def validate(data):
    """Reject malformed plans and verify exact row-major complete partition."""
    if not isinstance(data,dict) or type(data.get("tiles")) is not list or not data["tiles"]: raise ValueError("missing tiles")
    try:
        first=data["tiles"][0]
        rebuilt=plan(data["width"],data["height"],first["width"],first["height"],data["samples"])
    except (KeyError,TypeError,IndexError): raise ValueError("malformed plan") from None
    # Python bool == int, so compare canonical JSON types as well as values.
    if json.dumps(rebuilt,sort_keys=True,allow_nan=False)!=json.dumps(data,sort_keys=True,allow_nan=False): raise ValueError("noncanonical/gapped/overlapping plan")
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width",type=int,default=3840); p.add_argument("--height",type=int,default=2160)
    p.add_argument("--tile-width",type=int,default=960); p.add_argument("--tile-height",type=int,default=540)
    p.add_argument("--samples",type=int,default=116)
    a=p.parse_args(); data=plan(a.width,a.height,a.tile_width,a.tile_height,a.samples); validate(data); print(json.dumps(data,indent=2))
if __name__=="__main__": main()
