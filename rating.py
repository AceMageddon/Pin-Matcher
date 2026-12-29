import numpy as np
import vision
from data import Data


def similarity(words):
    vectors = vision.readwords(words)
    value = Data.pvectors[:, 0] @ vectors.T
    if Data.pvectors.shape[1] > 1:
        closer = (Data.pvectors[:, 1:] @ vectors.T).max(axis=1)
        value = (value + closer) / 2
    return value.max(axis=1)


def percent(value):
    place = np.argsort(np.argsort(value, kind='stable'), kind='stable')
    return 100 * place / max(len(value) - 1, 1)


def even(value):
    spread = value.std()
    if spread < 0.000001:
        spread = 1
    return (value - value.mean()) / spread


def ratepins():
    simple = ['a picture', 'an illustration', 'an image', 'a drawing', 'a character', 'a person']
    words = simple.copy()
    for i in range(len(Data.klabel)):
        words = words + Data.kphrases[i] + Data.kopposite[i]
    vision.readwords(words)

    plain = 0
    for word in simple:
        plain = plain + similarity([word]) / 6

    Data.pvalue = np.zeros((len(Data.pfile), len(Data.klabel)))
    Data.ppercent = np.zeros((len(Data.pfile), len(Data.klabel)))
    spread = []
    wanted = []
    for i in range(len(Data.klabel)):
        value = similarity(Data.kphrases[i])
        if len(Data.kopposite[i]) > 0:
            value = value - similarity(Data.kopposite[i])
        else:
            value = value - plain / 2
        Data.pvalue[:, i] = value - np.median(value)
        Data.ppercent[:, i] = percent(value)
        spread.append(value.std())
        if Data.kavoid[i] == 0:
            wanted.append(value.std())
    if len(wanted) == 0:
        wanted = spread
    usual = 1
    if len(wanted) > 0 and np.median(wanted) > 0.000001:
        usual = np.median(wanted)
    Data.pvalue = Data.pvalue / usual
    Data.kstrength = [round(float(value / usual), 2) for value in spread]

    total = np.zeros(len(Data.pfile))
    for i in range(len(Data.klabel)):
        if Data.kavoid[i] == 0:
            total = total + Data.kweight[i] * Data.pvalue[:, i]
        if Data.kavoid[i] == 1:
            total = total - Data.kweight[i] * np.maximum(Data.pvalue[:, i], 0)
    total = even(total)

    rateabout()
    if Data.aboutweight > 0:
        total = total + Data.aboutweight * Data.pabout

    ratelikes()
    if Data.likeweight > 0:
        total = total + Data.likeweight * Data.plike

    Data.pscore = np.zeros(len(Data.pfile))
    if total.max() - total.min() > 0.000001:
        Data.pscore = 100 * (total - total.min()) / (total.max() - total.min())
    Data.porder = np.argsort(-total, kind='stable').tolist()


def rateabout():
    Data.aboutweight = 0.5
    Data.ownabout = 1
    for text in Data.about:
        if len(Data.processor.tokenizer(text.lower())['input_ids']) > 64:
            print('This description is too long for the model, its end will not count: ' + text)
    if len(Data.about) == 0:
        Data.aboutweight = 0.25
        Data.ownabout = 0
        labels = []
        for i in range(len(Data.klabel)):
            if Data.kavoid[i] == 0 and Data.kweight[i] > 0:
                labels.append(Data.klabel[i])
        if len(labels) > 0:
            Data.about = [', '.join(labels)]
    if len(Data.about) == 0:
        Data.aboutweight = 0
    if Data.aboutweight > 0:
        value = (Data.pvectors[:, 0] @ vision.readwords(Data.about).T).max(axis=1)
        Data.pabout = even(value)
        Data.paboutpercent = percent(value)


def ratelikes():
    Data.likeweight = 0
    if len(Data.like) > 0:
        value = (Data.pvectors[:, 0] @ vision.readlikes().T).max(axis=1)
        Data.likeweight = 0.75
        Data.plike = even(value)
        Data.plikepercent = percent(value)
