import argparse
from pathlib import Path
from PIL import Image, ImageChops


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--padding",type=int,default=60)
    args=ap.parse_args()
    path=Path(args.image)
    image=Image.open(path).convert("RGB")
    background=Image.new("RGB",image.size,image.getpixel((image.width-1,image.height-1)))
    bbox=ImageChops.difference(image,background).getbbox()
    if not bbox:
        raise SystemExit("image contains no foreground")
    bottom=min(image.height,bbox[3]+args.padding)
    image.crop((0,0,image.width,bottom)).save(path,optimize=True)
    print(f"trimmed {image.width}x{bottom}")


if __name__=="__main__": main()
