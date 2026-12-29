import os


class Data:
    lines = []
    command = ''
    value = ''

    board = ''
    query = ''
    typed = []
    like = []
    limit = 0
    shuffle = 0
    seed = 0
    results = 100
    detail = 2
    download = 1
    export = 0
    exportfolder = ''
    fullsize = 0
    cookies = ''
    browser = ''
    name = ''
    page = 1
    root = os.path.dirname(os.path.abspath(__file__))
    home = root + '/data'
    modelname = 'google/siglip2-so400m-patch14-384'

    online = 0
    boardname = ''
    folder = ''
    images = ''
    listing = None
    amount = 0
    seen = 0
    sizes = {}
    problem = ''
    listed = []
    listedfrom = ''
    pins = {}
    files = []

    model = None
    processor = None
    loaded = ''
    device = ''
    words = {}
    vectors = {}

    pfile = []
    pkey = []
    purl = []
    plink = []
    ptitle = []
    ptext = []
    pcopies = []
    pvectors = None
    ptiny = None
    pvalue = None
    ppercent = None
    pabout = None
    paboutpercent = None
    plike = None
    plikepercent = None
    pscore = []
    porder = []

    klabel = []
    kphrases = []
    kopposite = []
    kweight = []
    kavoid = []
    kstrength = []
    about = []
    ownabout = 0
    aboutweight = 0
    likeweight = 0
    avoid = 0
