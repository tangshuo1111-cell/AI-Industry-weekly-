import sys
from pathlib import Path
from PIL import Image, ImageDraw

for folder_name in sys.argv[1:]:
    folder=Path(folder_name); files=sorted(folder.glob('*.jpg'))
    thumbs=[]
    for index,file in enumerate(files,1):
        image=Image.open(file).convert('RGB'); image.thumbnail((520,735))
        canvas=Image.new('RGB',(540,775),'white'); canvas.paste(image,((540-image.width)//2,25));
        ImageDraw.Draw(canvas).text((12,5),f'Page {index}',fill='black'); thumbs.append(canvas)
    cols=3; rows=(len(thumbs)+cols-1)//cols
    sheet=Image.new('RGB',(cols*540,rows*775),(220,220,220))
    for i,image in enumerate(thumbs): sheet.paste(image,((i%cols)*540,(i//cols)*775))
    sheet.save(folder/'contact-sheet.jpg',quality=88)
    print(folder/'contact-sheet.jpg')
