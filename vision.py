import os
import re
import urllib.request
import numpy as np
import pinterest
import torch
from concurrent.futures import ThreadPoolExecutor
from data import Data
from huggingface_hub import try_to_load_from_cache
from PIL import Image, ImageOps
from tqdm import tqdm
from transformers import AutoModel, AutoProcessor
from transformers.utils import logging

logging.set_verbosity_error()
logging.disable_progress_bar()


def loadmodel():
    if Data.loaded != Data.modelname:
        Data.device = 'cpu'
        numbers = torch.float32
        place = 'processor, it will take a while'
        if torch.cuda.is_available():
            Data.device = 'cuda'
            numbers = torch.float16
            place = 'graphics card, ' + torch.cuda.get_device_name(0)
        if Data.detail == 2:
            Data.detail = 0
            if Data.device == 'cuda':
                Data.detail = 1
        here = os.path.isdir(Data.modelname)
        if here == False:
            for file in ['model.safetensors', 'model.safetensors.index.json']:
                if type(try_to_load_from_cache(Data.modelname, file)) == str:
                    here = True
        if here == False:
            print('The model ' + Data.modelname + ' has to be downloaded first, this happens only once.')
            urllib.request.urlopen('https://huggingface.co', timeout=30).close()
        print('Waking up the model on your ' + place + '...')
        Data.model = None
        Data.words = {}
        Data.loaded = ''
        Data.processor = AutoProcessor.from_pretrained(Data.modelname, local_files_only=here)
        Data.model = AutoModel.from_pretrained(Data.modelname, dtype=numbers, local_files_only=here)
        Data.model = Data.model.to(Data.device).eval()
        Data.loaded = Data.modelname


def openpicture(file):
    picture = Image.open(file)
    picture.draft('RGB', (1536, 1536))
    picture = ImageOps.exif_transpose(picture)
    if 'A' in picture.getbands() or 'transparency' in picture.info:
        picture = picture.convert('RGBA')
        picture = Image.alpha_composite(Image.new('RGBA', picture.size, 'white'), picture)
    picture = picture.convert('RGB')
    picture.thumbnail((1536, 1536))
    return picture


def preparepin(i):
    try:
        picture = openpicture(Data.pfile[i])
        small = picture.copy()
        small.thumbnail((480, 960))
        small.save(Data.folder + '/thumbs/' + Data.pkey[i] + '.jpg', quality=82)
        tiny = np.array(picture.resize((24, 24), Image.Resampling.BOX))
        views = [picture]
        w, h = picture.size
        side = min(w, h, round(max(w, h) * 0.6))
        if Data.detail == 1 and h >= w:
            x = (w - side) // 2
            y = (h - side) // 2
            views.append(picture.crop((x, 0, x + side, side)))
            views.append(picture.crop((x, y, x + side, y + side)))
        if Data.detail == 1 and h < w:
            y = (h - side) // 2
            views.append(picture.crop((0, y, side, y + side)))
            views.append(picture.crop((w - side, y, w, y + side)))
        return preparepixels(views), tiny
    except Exception:
        return None


def preparepixels(views):
    return Data.processor.image_processor(images=views, return_tensors='pt')['pixel_values']


def look(pixels):
    with torch.inference_mode():
        vectors = Data.model.get_image_features(pixel_values=pixels.to(Data.device, Data.model.dtype)).pooler_output
    return torch.nn.functional.normalize(vectors.float(), dim=-1).cpu().numpy()


def vectorfile(i):
    file = Data.folder + '/vectors/' + re.sub('[^A-Za-z0-9]+', '-', Data.modelname).strip('-') + '/' + Data.pkey[i]
    if Data.detail == 0:
        file = file + '_whole'
    return file + '.npz'


def lookatpins():
    os.makedirs(Data.folder + '/thumbs', exist_ok=True)
    os.makedirs(os.path.dirname(vectorfile(0)), exist_ok=True)
    todo = []
    for i in range(len(Data.pfile)):
        if os.path.exists(vectorfile(i)) == False or os.path.exists(Data.folder + '/thumbs/' + Data.pkey[i] + '.jpg') == False:
            todo.append(i)
    if len(todo) > 0:
        pool = ThreadPoolExecutor(4)
        bar = tqdm(total=len(todo), desc='Looking at the pins', unit=' pins')
        coming = pool.map(preparepin, todo[:8])
        for start in range(0, len(todo), 8):
            prepared = list(coming)
            coming = pool.map(preparepin, todo[start + 8:start + 16])
            ready = []
            for i, result in zip(todo[start:start + 8], prepared):
                if result != None:
                    ready.append([i, result[0], result[1]])
            if len(ready) > 0:
                vectors = look(torch.cat([pin[1] for pin in ready])).astype(np.float16)
                vectors = vectors.reshape(len(ready), -1, vectors.shape[1])
                for j in range(len(ready)):
                    np.savez(vectorfile(ready[j][0]) + '.part.npz', vectors=vectors[j], tiny=ready[j][2])
                    os.replace(vectorfile(ready[j][0]) + '.part.npz', vectorfile(ready[j][0]))
            bar.update(len(todo[start:start + 8]))
        bar.close()
        pool.shutdown()
    readvectors()


def readvectors():
    keep = []
    for i in range(len(Data.pfile)):
        if vectorfile(i) not in Data.vectors and os.path.exists(vectorfile(i)):
            f = np.load(vectorfile(i))
            Data.vectors[vectorfile(i)] = [f['vectors'], f['tiny']]
            f.close()
        if vectorfile(i) in Data.vectors:
            keep.append(i)
    if len(keep) < len(Data.pfile):
        print('Left out, could not be opened: ' + str(len(Data.pfile) - len(keep)))
        pinterest.keeppins(keep)
    if len(keep) > 0:
        Data.pvectors = np.stack([Data.vectors[vectorfile(i)][0] for i in range(len(keep))]).astype(np.float32)
        Data.ptiny = np.stack([Data.vectors[vectorfile(i)][1] for i in range(len(keep))]).astype(np.float32)


def findcopies():
    tiny = torch.tensor(Data.ptiny.reshape(len(Data.ptiny), -1), device=Data.device)
    shape = torch.nn.functional.normalize(tiny - tiny.mean(dim=1, keepdim=True), dim=1)
    copyof = [-1] * len(Data.pfile)
    for start in range(0, len(Data.pfile), 1000):
        difference = torch.cdist(tiny[start:start + 1000], tiny, p=1) / 1728
        same = (difference < 3) & (shape[start:start + 1000] @ shape.T > 0.95)
        for i, j in torch.nonzero(same).tolist():
            i = i + start
            if i < j and copyof[i] == -1 and copyof[j] == -1:
                copyof[j] = i
    keep = []
    for i in range(len(Data.pfile)):
        if copyof[i] == -1:
            keep.append(i)
        else:
            Data.pcopies[copyof[i]].append(Data.purl[i] or Data.pfile[i])
    if len(keep) < len(Data.pfile):
        print('Left out, copies of other pins: ' + str(len(Data.pfile) - len(keep)))
        Data.pvectors = Data.pvectors[keep]
        pinterest.keeppins(keep)


def readwords(words):
    new = []
    for word in words:
        if word not in Data.words and word not in new:
            new.append(word)
    for start in range(0, len(new), 64):
        part = [word.lower() for word in new[start:start + 64]]
        text = Data.processor.tokenizer(part, padding='max_length', max_length=64, truncation=True, return_tensors='pt')
        with torch.inference_mode():
            vectors = Data.model.get_text_features(input_ids=text['input_ids'].to(Data.device)).pooler_output
        vectors = torch.nn.functional.normalize(vectors.float(), dim=-1).cpu().numpy()
        for i in range(len(part)):
            Data.words[new[start + i]] = vectors[i]
    return np.stack([Data.words[word] for word in words])


def readlikes():
    vectors = []
    for file in Data.like:
        vectors.append(look(preparepixels([openpicture(file)]))[0])
    return np.stack(vectors)
