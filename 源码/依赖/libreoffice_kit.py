# 上游 npm：@deepseek-ai/libreoffice-kit（独立发布的 LibreOffice kit 入口）
# 本地用纯 Python 与 Pillow 实现同等能力，不依赖 npm、Node 或系统 LibreOffice。
from __future__ import annotations
import csv,io,hashlib,os,re,shutil,zipfile,zlib
import xml.etree.ElementTree as 元素树
from dataclasses import dataclass as 数据类
from functools import lru_cache as 缓存
from xml.sax.saxutils import escape as 转义xml
from PIL import Image as 图像模块,ImageDraw as 绘图模块,ImageFont as 字体模块

__all__=['转换器','转换错误','转换选项','创建转换器','渲染请求','转换请求','图片请求','渲染结果','图片结果','图像描述','转换器拆除错误']

图像扩展=('doc','docx','odt','xls','xlsx','ods','ppt','pptx','odp','pdf')
文档族={
    'doc':'text','docx':'text','odt':'text',
    'xls':'spreadsheet','xlsx':'spreadsheet','ods':'spreadsheet',
    'ppt':'presentation','pptx':'presentation','odp':'presentation',
    'pdf':'pdf',
}
转换矩阵={
    'text':('pdf','docx','odt','txt'),
    'spreadsheet':('pdf','xlsx','ods','csv'),
    'presentation':('pdf','pptx','odp'),
}
重算输出=('xlsx','ods')

页面宽像素=794
页面高像素=1123
边距像素=56

字体候选={
    False:(
        'C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simsun.ttc','C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/arial.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/System/Library/Fonts/PingFang.ttc','/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
    ),
    True:(
        'C:/Windows/Fonts/msyhbd.ttc','C:/Windows/Fonts/simhei.ttf','C:/Windows/Fonts/arialbd.ttf',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/System/Library/Fonts/PingFang.ttc',
    ),
}

@数据类(frozen=True)
class 转换选项:
    '转换器资源上限，数值来自上游 ConverterOptions 的默认值'
    超时毫秒:int=120000
    最大输入字节:int=64*1024*1024
    最大输出字节:int=128*1024*1024
    最大图像分辨率:int=144
    最大归档条数:int=20000
    最大解压字节:int=512*1024*1024

@数据类(frozen=True)
class 渲染请求:
    '转成 PDF 的输入与输出路径，输出必须不存在'
    输入路径:str
    输出路径:str

@数据类(frozen=True)
class 转换请求:
    '转成目标格式，目标格式由输出路径扩展名决定'
    输入路径:str
    输出路径:str
    工作表:str|None=None

@数据类(frozen=True)
class 图片请求:
    '把文档页面、幻灯片或工作表区域渲染成 PNG'
    输入路径:str
    输出目录:str
    页码:object=None
    工作表:str|None=None
    区域:str|None=None
    分辨率:int|None=None
    最大图片数:int=100
    最大像素:int=16777216
    最大边长:int=8192

@数据类(frozen=True)
class 渲染结果:
    '一次转换的引擎与缺失字体信息'
    后端:str
    缺失字体:tuple
    页数:int|None=None

@数据类(frozen=True)
class 图像描述:
    '一张渲染出的 PNG 及其来源位置'
    序号:int
    路径:str
    宽:int
    高:int
    字节数:int
    页:int|None=None
    工作表:str|None=None
    区域:str|None=None
    矩形:tuple=(0.0,0.0,0.0,0.0)

@数据类(frozen=True)
class 图片结果:
    '整批图片的清单'
    后端:str
    光栅引擎:str
    输入路径:str
    源摘要:str
    分辨率:int
    总页数:int
    图像:tuple
    缺失字体:tuple

class 转换错误(RuntimeError):
    '文档转换失败，类别沿用上游 ConversionError 的分类'
    def __init__(自身,类别:str,消息:str,原因:object=None):
        super().__init__(消息)
        自身.类别=类别
        if isinstance(原因,BaseException):
            自身.__cause__=原因

class 转换器拆除错误(转换错误):
    '转换器拆除后再次调用'
    def __init__(自身):
        super().__init__('unavailable','转换器已拆除，不能继续使用。')

@数据类(frozen=True)
class 文本行:
    '排版前的一行文本，样式决定字号与粗细'
    文本:str
    样式:str='normal'

@数据类(frozen=True)
class 文档页:
    '一张逻辑页面，文档按页流式排版，幻灯片一页对应一张幻灯片'
    行:tuple=()

@数据类(frozen=True)
class 文档模型:
    '文字、演示与纯文本共用的中间模型'
    标题:str
    页:tuple=()

@数据类(frozen=True)
class 单元格:
    '工作表中的一个格子，公式带前导等号，值是最近一次缓存值'
    地址:str
    行:int
    列:int
    值:object=None
    公式:str|None=None

@数据类(frozen=True)
class 工作表:
    '一张工作表，单元格按地址存放'
    名称:str
    可见:bool
    单元格:tuple=()
    行数:int=1
    列数:int=1

@数据类(frozen=True)
class 工作簿:
    '一个工作簿的全部工作表'
    工作表:tuple=()

@缓存(maxsize=None)
def _字体(字号:int,粗体:bool=False):
    '加载中文字体，系统没有任何可用字体时退回 Pillow 自带位图字体'
    for 路径 in 字体候选[粗体]+字体候选[False]:
        if os.path.exists(路径):
            try:
                return 字体模块.truetype(路径,字号)
            except OSError:
                continue
    try:
        return 字体模块.load_default(字号)
    except TypeError:
        return 字体模块.load_default()

def _本地名(标签:str)->str:
    '去掉 XML 命名空间，只留标签本地名'
    if '}' in 标签:
        return 标签.rsplit('}',1)[1]
    if ':' in 标签:
        return 标签.rsplit(':',1)[1]
    return 标签

def _收集odf文本(节点:object)->str:
    '收集 ODF 段落内的正文、空格、制表与换行'
    块=[]
    if 节点.text:
        块.append(节点.text)
    for 子 in 节点:
        标=_本地名(子.tag)
        if 标=='s':
            次数=子.get('{urn:oasis:names:tc:opendocument:xmlns:text:1.0}c') or '1'
            try:
                块.append(' '*max(int(次数),1))
            except ValueError:
                块.append(' ')
        elif 标=='tab':
            块.append('\t')
        elif 标=='line-break':
            块.append('\n')
        elif 标 not in ('p','h','annotation'):
            块.append(_收集odf文本(子))
        elif 标 in ('p','h'):
            块.append(_收集odf文本(子))
        if 子.tail:
            块.append(子.tail)
    return ''.join(块)

def _解码xml(数据:bytes)->str:
    '按 XML 声明的 BOM 或 UTF-8 解码'
    if 数据[:2] in (b'\xff\xfe',b'\xfe\xff'):
        return 数据.decode('utf-16')
    if 数据[:3]==b'\xef\xbb\xbf':
        return 数据.decode('utf-8-sig')
    return 数据.decode('utf-8',errors='replace')

def _列字母转号(字母:str)->int:
    'A 是 0，AA 是 26'
    号=0
    for 字 in 字母.upper():
        if 'A'<=字<='Z':
            号=号*26+(ord(字)-64)
    return 号-1

def _号转列字母(号:int)->str:
    '0 转成 A'
    文本=''
    值=号+1
    while 值>0:
        余=(值-1)%26
        文本=chr(65+余)+文本
        值=(值-1)//26
    return 文本

def _拆地址(地址:str)->tuple:
    '把 A1 拆成从 0 起的行与列'
    匹配=re.match(r'^\$?([A-Za-z]{1,3})\$?(\d+)$',地址.strip())
    if 匹配 is None:
        raise 转换错误('invalid-document','单元格地址无效：'+地址)
    return int(匹配.group(2))-1,_列字母转号(匹配.group(1))

def _拼地址(行:int,列:int)->str:
    '从 0 起的行列拼回 A1'
    return _号转列字母(列)+str(行+1)

def _值转文本(值:object)->str:
    '把单元格值转成显示文本'
    if 值 is None:
        return ''
    if isinstance(值,bool):
        return 'TRUE' if 值 else 'FALSE'
    if isinstance(值,float):
        if 值==int(值) and abs(值)<1e15:
            return str(int(值))
        return format(值,'.15g')
    return str(值)

def _文本转数(值:object)->float:
    '公式运算取数值，非数字按 0 处理'
    if 值 is None or isinstance(值,bool):
        return 0.0
    if isinstance(值,(int,float)):
        return float(值)
    文本=str(值).strip()
    try:
        return float(文本)
    except ValueError:
        return 0.0

################################ 文档解析 ################################

def _表格行文本(行:list)->str:
    '表格行用竖线拼成一行显示文本'
    return ' | '.join(格.strip() for 格 in 行)

def _解析docx(字节:bytes)->文档模型:
    '读取 docx 正文段落与表格'
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        内容=包.read('word/document.xml')
    根=元素树.fromstring(_解码xml(内容))
    行列表=[]
    def 收段落(节点):
        '段落文本与标题级别'
        文本=''.join((子.text or '') for 子 in 节点.iter() if _本地名(子.tag)=='t')
        if 文本.strip()=='':
            return
        样式='normal'
        级别=0
        for 子 in 节点.iter():
            标=_本地名(子.tag)
            if 标=='pStyle':
                值=子.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val') or 子.get('val') or ''
                if 'Title' in 值 or '标题' in 值:
                    样式='title'
                elif 'Heading' in 值 or 'heading' in 值:
                    样式='heading'
            if 标=='outlineLvl':
                级别文本=子.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val') or 子.get('val') or ''
                if 级别文本.isdigit():
                    级别=int(级别文本)
        if 级别>0 and 样式=='normal':
            样式='heading'
        行列表.append(文本行(文本,样式))
    def 收表(表节点):
        '逐行读表格单元格'
        for 行节点 in 表节点:
            if _本地名(行节点.tag)!='tr':
                continue
            格列表=[]
            for 格节点 in 行节点:
                if _本地名(格节点.tag)!='tc':
                    continue
                格文本=' '.join(''.join((子.text or '') for 子 in 段.iter() if _本地名(子.tag)=='t') for 段 in 格节点.iter() if _本地名(段.tag)=='p')
                格列表.append(格文本.strip())
            if len(格列表)>0:
                行列表.append(文本行(_表格行文本(格列表),'table'))
    def 遍历(节点):
        '按正文顺序遍历段落、表格与内容控件'
        for 子 in 节点:
            标=_本地名(子.tag)
            if 标=='p':
                收段落(子)
            elif 标=='tbl':
                收表(子)
            elif 标 in ('sdt','sdtContent','body'):
                遍历(子)
    遍历(根)
    return 文档模型('',(文档页(tuple(行列表)),))

def _解析odt(字节:bytes)->文档模型:
    '读取 odt 段落、标题与表格'
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        内容=包.read('content.xml')
    根=元素树.fromstring(_解码xml(内容))
    行列表=[]
    def 收段落(节点,样式):
        '拼出段落内全部文本，空格元素单独处理'
        文本=_收集odf文本(节点).strip()
        if 文本!='':
            行列表.append(文本行(文本,样式))
    def 收表(表节点):
        '逐行读 ODF 表格'
        for 行节点 in 表节点:
            if _本地名(行节点.tag)!='table-row':
                continue
            格列表=[]
            for 格节点 in 行节点:
                if _本地名(格节点.tag) not in ('table-cell','covered-table-cell'):
                    continue
                格文本=_收集odf文本(格节点).strip()
                格列表.append(格文本)
            if len(格列表)>0:
                行列表.append(文本行(_表格行文本(格列表),'table'))
    def 遍历(节点):
        for 子 in 节点:
            标=_本地名(子.tag)
            if 标=='p':
                收段落(子,'normal')
            elif 标=='h':
                级别=子.get('{urn:oasis:names:tc:opendocument:xmlns:text:1.0}outline-level') or '1'
                收段落(子,'title' if 级别=='1' else 'heading')
            elif 标=='table':
                收表(子)
            else:
                遍历(子)
    遍历(根)
    return 文档模型('',(文档页(tuple(行列表)),))

def _解析pptx(字节:bytes)->文档模型:
    '读取 pptx 每张幻灯片的段落与表格，一页幻灯片一张逻辑页'
    页列表=[]
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        名表=包.namelist()
        页名=[]
        for 名 in 名表:
            匹配=re.match(r'^ppt/slides/slide(\d+)\.xml$',名)
            if 匹配 is not None:
                页名.append((int(匹配.group(1)),名))
        页名.sort()
        for _,名 in 页名:
            根=元素树.fromstring(_解码xml(包.read(名)))
            行列表=[]
            for 节点 in 根.iter():
                标=_本地名(节点.tag)
                if 标=='p':
                    # 只处理直接属于文本框的段落，表格内段落由表格统一收
                    文本=''.join((子.text or '') for 子 in 节点.iter() if _本地名(子.tag)=='t').strip()
                    if 文本!='' and not _在表内(根,节点):
                        行列表.append(文本行(文本,'normal'))
                elif 标=='tbl':
                    for 行节点 in 节点:
                        if _本地名(行节点.tag)!='tr':
                            continue
                        格列表=[]
                        for 格节点 in 行节点:
                            if _本地名(格节点.tag)!='tc':
                                continue
                            文本=''.join((子.text or '') for 子 in 格节点.iter() if _本地名(子.tag)=='t').strip()
                            格列表.append(文本)
                        if len(格列表)>0:
                            行列表.append(文本行(_表格行文本(格列表),'table'))
            页列表.append(文档页(tuple(行列表)))
    return 文档模型('',tuple(页列表))

def _在表内(根节点,目标:object)->bool:
    '判断段落是否位于表格内，避免重复收集'
    父表={}
    for 父 in 根节点.iter():
        for 子 in 父:
            父表[id(子)]=父
    当前=目标
    while id(当前) in 父表:
        当前=父表[id(当前)]
        if _本地名(当前.tag)=='tbl':
            return True
    return False

def _解析odp(字节:bytes)->文档模型:
    '读取 odp 每张 draw:page 的文字'
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        内容=包.read('content.xml')
    根=元素树.fromstring(_解码xml(内容))
    页列表=[]
    for 节点 in 根.iter():
        if _本地名(节点.tag)!='page':
            continue
        行列表=[]
        for 子 in 节点.iter():
            if _本地名(子.tag) not in ('p','h'):
                continue
            if _odp在表内(节点,子):
                continue
            文本=_收集odf文本(子).strip()
            if 文本!='':
                行列表.append(文本行(文本,'normal'))
        if len(行列表)>0:
            页列表.append(文档页(tuple(行列表)))
    if len(页列表)==0:
        页列表.append(文档页(()))
    return 文档模型('',tuple(页列表))

def _odp在表内(根节点,目标:object)->bool:
    '判断 ODF 节点是否位于表格内'
    父表={}
    for 父 in 根节点.iter():
        for 子 in 父:
            父表[id(子)]=父
    当前=目标
    while id(当前) in 父表:
        当前=父表[id(当前)]
        if _本地名(当前.tag)=='table':
            return True
    return False

def _解析纯文本(字节:bytes)->文档模型:
    '把 UTF-8 文本按行拆成段落'
    文本=字节.decode('utf-8-sig',errors='replace')
    行列表=[文本行(行,'normal') for 行 in 文本.splitlines()]
    return 文档模型('',(文档页(tuple(行列表)),))

def _解析pdf文本(字节:bytes)->文档模型:
    '尽力从 PDF 内容流提取文本，每个文本流当作一页'
    页列表=[]
    for 流 in re.findall(rb'stream\r?\n(.*?)\r?\nendstream',字节,re.S):
        数据=流
        if 数据[:2]==b'\x78\x9c' or 数据[:2]==b'\x78\xda' or 数据[:1]==b'\x78':
            try:
                数据=zlib.decompress(数据)
            except zlib.error:
                数据=流
        行列表=[]
        for 段 in re.findall(rb'BT(.*?)ET',数据,re.S):
            文本段=[]
            for 串 in re.findall(rb'\((?:\\.|[^\\)])*\)',段):
                内容=串[1:-1]
                内容=内容.replace(b'\\(',b'(').replace(b'\\)',b')').replace(b'\\\\',b'\\')
                文本段.append(内容.decode('latin-1',errors='replace'))
            合并=''.join(文本段).strip()
            if 合并!='':
                行列表.append(文本行(合并,'normal'))
        if len(行列表)>0:
            页列表.append(文档页(tuple(行列表)))
    if len(页列表)==0:
        页列表.append(文档页(()))
    return 文档模型('',tuple(页列表))

def _解析工作簿xlsx(字节:bytes)->工作簿:
    '读取 xlsx 的工作表、共享串、值与原公式'
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        名表={名.lower():名 for 名 in 包.namelist()}
        def 读(名:str)->bytes|None:
            真=名表.get(名.lower())
            if 真 is None:
                return None
            return 包.read(真)
        共享=[]
        共享数据=读('xl/sharedStrings.xml')
        if 共享数据 is not None:
            根=元素树.fromstring(_解码xml(共享数据))
            for 项 in 根:
                if _本地名(项.tag)=='si':
                    共享.append(''.join((子.text or '') for 子 in 项.iter() if _本地名(子.tag)=='t'))
        关系={}
        关系数据=读('xl/_rels/workbook.xml.rels')
        if 关系数据 is not None:
            根=元素树.fromstring(_解码xml(关系数据))
            for 节点 in 根:
                if _本地名(节点.tag)=='Relationship':
                    标=节点.get('Id') or ''
                    目标=节点.get('Target') or ''
                    if 目标.startswith('/'):
                        目标=目标[1:]
                    elif not 目标.startswith('xl/'):
                        目标='xl/'+目标.lstrip('./')
                    关系[标]=目标
        簿数据=读('xl/workbook.xml')
        if 簿数据 is None:
            raise 转换错误('invalid-document','xlsx 缺少 workbook.xml。')
        簿根=元素树.fromstring(_解码xml(簿数据))
        表信息=[]
        for 节点 in 簿根.iter():
            if _本地名(节点.tag)!='sheet':
                continue
            名称=节点.get('name') or ('Sheet'+str(len(表信息)+1))
            状态=节点.get('state') or 'visible'
            关系标识=None
            for 键,值 in 节点.attrib.items():
                if 键.endswith('}id') or 键=='r:id' or 键=='id':
                    关系标识=值
            路径=关系.get(关系标识 or '')
            if 路径 is None:
                路径='xl/worksheets/sheet'+str(len(表信息)+1)+'.xml'
            表信息.append((名称,状态!='hidden' and 状态!='veryHidden',路径))
        表列表=[]
        for 名称,可见,路径 in 表信息:
            数据=读(路径)
            if 数据 is None:
                raise 转换错误('invalid-document','xlsx 缺少工作表 '+名称+'。')
            格列表=[]
            最大行=0
            最大列=0
            根=元素树.fromstring(_解码xml(数据))
            for 节点 in 根.iter():
                if _本地名(节点.tag)!='c':
                    continue
                地址=节点.get('r') or 'A1'
                try:
                    行,列=_拆地址(地址)
                except 转换错误:
                    continue
                类型=节点.get('t') or ''
                公式=None
                原始值=None
                for 子 in 节点:
                    标=_本地名(子.tag)
                    if 标=='f':
                        公式='='+(子.text or '')
                    elif 标=='v':
                        原始值=子.text
                    elif 标=='is':
                        原始值=''.join((孙.text or '') for 孙 in 子.iter() if _本地名(孙.tag)=='t')
                值=原始值
                if 类型=='s' and 原始值 is not None:
                    try:
                        值=共享[int(原始值)]
                    except (ValueError,IndexError):
                        值=原始值
                elif 类型=='inlineStr':
                    值=原始值 or ''
                elif 类型=='b':
                    值=(原始值=='1')
                elif 类型=='str':
                    值=原始值 or ''
                elif 原始值 is not None:
                    try:
                        if '.' in 原始值 or 'e' in 原始值.lower():
                            值=float(原始值)
                        else:
                            值=int(原始值)
                    except ValueError:
                        值=原始值
                格列表.append(单元格(地址,行,列,值,公式))
                最大行=max(最大行,行+1)
                最大列=max(最大列,列+1)
            表列表.append(工作表(名称,可见,tuple(格列表),max(最大行,1),max(最大列,1)))
    return 工作簿(tuple(表列表))

def _解析工作簿ods(字节:bytes)->工作簿:
    '读取 ods 工作表、值与公式'
    with zipfile.ZipFile(io.BytesIO(字节)) as 包:
        内容=包.read('content.xml')
    根=元素树.fromstring(_解码xml(内容))
    表列表=[]
    命名空间={
        'table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
        'office':'urn:oasis:names:tc:opendocument:xmlns:office:1.0',
        'text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0',
    }
    for 表节点 in 根.iter():
        if _本地名(表节点.tag)!='table' or 表节点.tag!='{'+命名空间['table']+'}table':
            continue
        名称=表节点.get('{'+命名空间['table']+'}name') or ('Sheet'+str(len(表列表)+1))
        可见=(表节点.get('{'+命名空间['table']+'}display') or 'true')!='false'
        格列表=[]
        行号=0
        最大列=0
        for 行节点 in 表节点:
            if _本地名(行节点.tag)!='table-row':
                continue
            重复=int(行节点.get('{'+命名空间['table']+'}number-rows-repeated') or '1')
            重复=min(重复,10000)
            列号=0
            for 格节点 in 行节点:
                标=_本地名(格节点.tag)
                if 标 not in ('table-cell','covered-table-cell'):
                    continue
                列重复=int(格节点.get('{'+命名空间['table']+'}number-columns-repeated') or '1')
                列重复=min(列重复,1000)
                类型=格节点.get('{'+命名空间['office']+'}value-type') or ''
                原始=格节点.get('{'+命名空间['office']+'}value')
                公式=格节点.get('{'+命名空间['table']+'}formula')
                文本=''
                for 段 in 格节点:
                    if _本地名(段.tag)=='p':
                        文本+=_收集odf文本(段)
                if 公式:
                    公式='='+公式
                值=None
                if 类型 in ('float','percentage','currency'):
                    try:
                        值=float(原始) if 原始 is not None else _文本转数(文本)
                    except ValueError:
                        值=文本
                elif 类型=='boolean':
                    值=(格节点.get('{'+命名空间['office']+'}boolean-value')=='true')
                elif 类型=='date':
                    值=格节点.get('{'+命名空间['office']+'}date-value') or 文本
                else:
                    值=文本 if 文本!='' else None
                for 偏移 in range(列重复):
                    列=列号+偏移
                    if 值 is not None or 公式:
                        for 行偏移 in range(重复):
                            行=行号+行偏移
                            格列表.append(单元格(_拼地址(行,列),行,列,值,公式))
                    最大列=max(最大列,列+1)
                列号+=列重复
            行号+=重复
            最大列=max(最大列,列号)
        表列表.append(工作表(名称,可见,tuple(格列表),max(行号,1),max(最大列,1)))
    return 工作簿(tuple(表列表))

def _读取工作簿(字节:bytes,扩展:str)->工作簿:
    '按扩展名读取工作簿'
    if 扩展=='xlsx':
        return _解析工作簿xlsx(字节)
    if 扩展=='ods':
        return _解析工作簿ods(字节)
    if 扩展=='xls':
        raise 转换错误('unsupported-format','旧版 .xls 二进制工作簿暂不支持，请另存为 xlsx 或 ods 后再试。')
    raise 转换错误('unsupported-format','不支持的表格格式：'+扩展)

def _工作簿转文档(工作簿对象:工作簿,只工作表:str|None=None)->文档模型:
    '把每张可见工作表显示成一页文本网格'
    页列表=[]
    for 表 in 工作簿对象.工作表:
        if not 表.可见:
            continue
        if 只工作表 is not None and 表.名称!=只工作表:
            continue
        映射={格.行*100000+格.列:格.值 for 格 in 表.单元格}
        行列表=[]
        for 行 in range(表.行数):
            格文本=[]
            for 列 in range(表.列数):
                格文本.append(_值转文本(映射.get(行*100000+列)))
            if any(项!='' for 项 in 格文本):
                行列表.append(文本行(' | '.join(格文本),'table'))
        if len(行列表)==0:
            行列表.append(文本行('（空工作表）','normal'))
        页列表.append(文档页(tuple([文本行(表.名称,'heading')]+行列表)))
    if len(页列表)==0:
        raise 转换错误('invalid-document','工作簿中没有可显示的工作表。')
    return 文档模型('',tuple(页列表))

def _读取文档(字节:bytes,扩展:str)->文档模型:
    '按扩展名读取文字或演示文档'
    if 扩展=='docx':
        return _解析docx(字节)
    if 扩展=='odt':
        return _解析odt(字节)
    if 扩展=='pptx':
        return _解析pptx(字节)
    if 扩展=='odp':
        return _解析odp(字节)
    if 扩展=='pdf':
        return _解析pdf文本(字节)
    if 扩展 in ('txt','md','csv','tsv'):
        return _解析纯文本(字节)
    if 扩展 in ('doc','ppt'):
        raise 转换错误('unsupported-format','旧版二进制格式暂不支持，请另存为 '+扩展+'x 后再试。')
    raise 转换错误('unsupported-format','不支持的文档格式：'+扩展)

################################ 排版与光栅化 ################################

def _折行(文本:str,字体对象:object,最大宽:float)->list:
    '按像素宽折行，保留原有换行'
    结果=[]
    for 段 in 文本.split('\n'):
        if 段=='':
            结果.append('')
            continue
        当前=''
        for 字 in 段:
            试=当前+字
            if 字体对象.getlength(试)>最大宽 and 当前!='':
                结果.append(当前)
                当前=字
            else:
                当前=试
        if 当前!='' or len(段)==0:
            结果.append(当前)
    return 结果 if len(结果)>0 else ['']

def _样式字号(样式:str)->tuple:
    '返回样式对应的像素字号与是否粗体'
    if 样式=='title':
        return 30,True
    if 样式=='heading':
        return 22,True
    if 样式=='table':
        return 14,False
    return 16,False

def _渲染文档(文档对象:文档模型,分辨率:int)->list:
    '把逻辑页排版成多张 Pillow 图，超出一页自动续页'
    缩放=分辨率/96.0
    宽=max(int(round(页面宽像素*缩放)),64)
    高=max(int(round(页面高像素*缩放)),64)
    边距=max(int(round(边距像素*缩放)),8)
    最大宽=宽-边距*2
    图像列表=[]
    for 页 in 文档对象.页:
        图=图像模块.new('RGB',(宽,高),'white')
        画笔=绘图模块.Draw(图)
        y=边距
        def 新页()->tuple:
            '换一张白纸并重置纵坐标'
            新图=图像模块.new('RGB',(宽,高),'white')
            return 新图,绘图模块.Draw(新图),边距
        for 行 in 页.行:
            字号,粗体=_样式字号(行.样式)
            像素字号=max(int(round(字号*缩放)),6)
            字体对象=_字体(像素字号,粗体)
            行高=max(int(round(像素字号*1.55)),像素字号+2)
            前缀=''
            文本=行.文本
            if 行.样式=='normal' and 文本.startswith('- '):
                前缀='• '
                文本=文本[2:]
            for 折后 in _折行(前缀+文本,字体对象,最大宽):
                if y+行高>高-边距:
                    图像列表.append(图)
                    图,画笔,y=新页()
                画笔.text((边距,y),折后,fill=(20,20,20),font=字体对象)
                y+=行高
        if len(页.行)==0:
            pass
        图像列表.append(图)
    if len(图像列表)==0:
        图像列表.append(图像模块.new('RGB',(宽,高),'white'))
    return 图像列表

def _写pdf(图像列表:list,输出路径:str,分辨率:int):
    '用 Pillow 把页面图像打包成 PDF'
    转成rgb=[图.convert('RGB') if 图.mode!='RGB' else 图 for 图 in 图像列表]
    try:
        转成rgb[0].save(输出路径,'PDF',save_all=True,append_images=转成rgb[1:],resolution=float(分辨率))
    except OSError as 错误:
        raise 转换错误('invalid-output','PDF 写入失败：'+str(错误),错误) from 错误

################################ OOXML 与 ODF 写出 ################################

def _写docx(文档对象:文档模型,输出路径:str):
    '写出最小可用的 docx，每个段落保留标题级别'
    段落=[]
    for 页 in 文档对象.页:
        for 行 in 页.行:
            样式=''
            if 行.样式=='title':
                样式='<w:pPr><w:pStyle w:val="Title"/></w:pPr>'
            elif 行.样式=='heading':
                样式='<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            elif 行.样式=='table':
                样式='<w:pPr><w:pStyle w:val="TableText"/></w:pPr>'
            文本=转义xml(行.文本)
            段落.append('<w:p>'+样式+'<w:r><w:t xml:space="preserve">'+文本+'</w:t></w:r></w:p>')
    文档xml=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'+''.join(段落)+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>'
    )
    内容类型=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '</Types>'
    )
    关系=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    文档关系=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )
    样式=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:rPr><w:sz w:val="20"/></w:rPr></w:style>'
        '</w:styles>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('[Content_Types].xml',内容类型)
        包.writestr('_rels/.rels',关系)
        包.writestr('word/document.xml',文档xml)
        包.writestr('word/_rels/document.xml.rels',文档关系)
        包.writestr('word/styles.xml',样式)

def _写odt(文档对象:文档模型,输出路径:str):
    '写出最小可用的 odt'
    段落=[]
    for 页 in 文档对象.页:
        for 行 in 页.行:
            文本=转义xml(行.文本)
            if 行.样式 in ('title','heading'):
                段落.append('<text:h text:outline-level="1">'+文本+'</text:h>')
            else:
                段落.append('<text:p>'+文本+'</text:p>')
    内容=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.3">'
        '<office:body><office:text>'+''.join(段落)+'</office:text></office:body></office:document-content>'
    )
    清单=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
        '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        '</manifest:manifest>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('mimetype','application/vnd.oasis.opendocument.text',compress_type=zipfile.ZIP_STORED)
        包.writestr('content.xml',内容)
        包.writestr('META-INF/manifest.xml',清单)

def _写xlsx(工作簿对象:工作簿,输出路径:str):
    '写出最小可用的 xlsx，保留公式与缓存值'
    表xml列表=[]
    表覆盖=[]
    for 序号,表 in enumerate(工作簿对象.工作表,1):
        按行={}
        def 取列(格项):
            '按列号排序'
            return 格项.列
        for 格 in 表.单元格:
            按行.setdefault(格.行,[]).append(格)
        行xml=[]
        for 行号 in sorted(按行):
            格xml=[]
            for 格 in sorted(按行[行号],key=取列):
                属性=' r="'+格.地址+'"'
                if 格.公式 is not None:
                    公式文本=转义xml(格.公式[1:] if 格.公式.startswith('=') else 格.公式)
                    内部='<f>'+公式文本+'</f><v>'+转义xml(_值转文本(格.值))+'</v>'
                    格xml.append('<c'+属性+'>'+内部+'</c>')
                elif isinstance(格.值,bool):
                    格xml.append('<c'+属性+' t="b"><v>'+('1' if 格.值 else '0')+'</v></c>')
                elif isinstance(格.值,(int,float)):
                    格xml.append('<c'+属性+'><v>'+转义xml(_值转文本(格.值))+'</v></c>')
                elif 格.值 is not None:
                    格xml.append('<c'+属性+' t="inlineStr"><is><t xml:space="preserve">'+转义xml(str(格.值))+'</t></is></c>')
            行xml.append('<row r="'+str(行号+1)+'">'+''.join(格xml)+'</row>')
        维度='A1:'+_拼地址(max(表.行数-1,0),max(表.列数-1,0))
        表内容=(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<dimension ref="'+维度+'"/><sheetData>'+''.join(行xml)+'</sheetData></worksheet>'
        )
        表xml列表.append(表内容)
        表覆盖.append('<Override PartName="/xl/worksheets/sheet'+str(序号)+'.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    工作表节点=''.join(
        '<sheet name="'+转义xml(表.名称)+'" sheetId="'+str(序号)+'" r:id="rId'+str(序号)+'"/>'
        for 序号,表 in enumerate(工作簿对象.工作表,1)
    )
    簿xml=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>'+工作表节点+'</sheets></workbook>'
    )
    关系节点=''.join(
        '<Relationship Id="rId'+str(序号)+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet'+str(序号)+'.xml"/>'
        for 序号 in range(1,len(工作簿对象.工作表)+1)
    )
    簿关系=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+关系节点+'</Relationships>'
    )
    根关系=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    内容类型=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        +''.join(表覆盖)+'</Types>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('[Content_Types].xml',内容类型)
        包.writestr('_rels/.rels',根关系)
        包.writestr('xl/workbook.xml',簿xml)
        包.writestr('xl/_rels/workbook.xml.rels',簿关系)
        for 序号,内容 in enumerate(表xml列表,1):
            包.writestr('xl/worksheets/sheet'+str(序号)+'.xml',内容)

def _转odf公式(原文:str)->str:
    '把普通 A1 公式改写成 ODF 的 [.A1] 引用写法'
    占位=[]
    def 收范围(匹配):
        '范围先换占位，防止后续把终点再包一层'
        占位.append('[.'+匹配.group(1)+':.'+匹配.group(2)+']')
        return '\x00'+str(len(占位)-1)+'\x00'
    文本=re.sub(r'([A-Z]+\d+):([A-Z]+\d+)',收范围,原文)
    文本=re.sub(r'(?<![A-Za-z0-9_.])([A-Z]+\d+)(?![\d:])',r'[.\1]',文本)
    for 序号,片段 in enumerate(占位):
        文本=文本.replace('\x00'+str(序号)+'\x00',片段)
    return 文本

def _写ods(工作簿对象:工作簿,输出路径:str):
    '写出最小可用的 ods'
    表xml=[]
    for 表 in 工作簿对象.工作表:
        按行={}
        for 格 in 表.单元格:
            按行.setdefault(格.行,{})[格.列]=格
        行xml=[]
        上限列=max((max(行表) for 行表 in 按行.values() if len(行表)>0),default=0)
        for 行号 in range(max(表.行数,max(按行)+1 if len(按行)>0 else 0)):
            行表=按行.get(行号,{})
            格xml=[]
            for 列号 in range(max(表.列数,上限列+1)):
                格=行表.get(列号)
                if 格 is None or (格.值 is None and 格.公式 is None):
                    格xml.append('<table:table-cell/>')
                    continue
                公式属性=''
                if 格.公式 is not None:
                    原文=格.公式[1:] if 格.公式.startswith('=') else 格.公式
                    原文=_转odf公式(原文)
                    公式属性=' table:formula="of:='+转义xml(原文)+'"'
                if isinstance(格.值,bool):
                    格xml.append('<table:table-cell office:value-type="boolean" office:boolean-value="'+('true' if 格.值 else 'false')+'"'+公式属性+'><text:p>'+('TRUE' if 格.值 else 'FALSE')+'</text:p></table:table-cell>')
                elif isinstance(格.值,(int,float)):
                    格xml.append('<table:table-cell office:value-type="float" office:value="'+转义xml(_值转文本(格.值))+'"'+公式属性+'><text:p>'+转义xml(_值转文本(格.值))+'</text:p></table:table-cell>')
                else:
                    格xml.append('<table:table-cell office:value-type="string"'+公式属性+'><text:p>'+转义xml(_值转文本(格.值))+'</text:p></table:table-cell>')
            行xml.append('<table:table-row>'+''.join(格xml)+'</table:table-row>')
        表xml.append('<table:table table:name="'+转义xml(表.名称)+'">'+''.join(行xml)+'</table:table>')
    内容=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.3">'
        '<office:body><office:spreadsheet>'+''.join(表xml)+'</office:spreadsheet></office:body></office:document-content>'
    )
    清单=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
        '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        '</manifest:manifest>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('mimetype','application/vnd.oasis.opendocument.spreadsheet',compress_type=zipfile.ZIP_STORED)
        包.writestr('content.xml',内容)
        包.writestr('META-INF/manifest.xml',清单)

def _写pptx(文档对象:文档模型,输出路径:str):
    '写出最小可用的 pptx，每张逻辑页一张幻灯片'
    页列表=list(文档对象.页)
    if len(页列表)==0:
        页列表=[文档页(())]
    slides=[]
    for 序号,页 in enumerate(页列表,1):
        段落=[]
        for 行 in 页.行:
            文本=转义xml(行.文本)
            段落.append('<a:p><a:r><a:rPr lang="zh-CN" sz="1800"/><a:t>'+文本+'</a:t></a:r></a:p>')
        if len(段落)==0:
            段落.append('<a:p><a:endParaRPr lang="zh-CN"/></a:p>')
        幻灯片=(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Content"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="457200" y="457200"/><a:ext cx="8229600" cy="4686300"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>'+''.join(段落)+'</p:txBody></p:sp>'
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        )
        slides.append(幻灯片)
    演示xml=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:sldIdLst>'+''.join('<p:sldId id="'+str(256+序号)+'" r:id="rId'+str(序号+1)+'"/>' for 序号 in range(len(页列表)))+'</p:sldIdLst>'
        '<p:sldSz cx="9144000" cy="6858000" type="screen4x3"/><p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>'
    )
    演示关系=[
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
    ]
    for 序号 in range(len(页列表)):
        演示关系.append('<Relationship Id="rId'+str(序号+2)+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide'+str(序号+1)+'.xml"/>')
    def 写关系(节点:str)->str:
        '把关系节点包成完整关系文件'
        return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+节点+'</Relationships>'
    主版=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr/></p:spTree></p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '</p:sldMaster>'
    )
    版式=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr/></p:spTree></p:cSld></p:sldLayout>'
    )
    覆盖=[
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
    ]
    for 序号 in range(1,len(页列表)+1):
        覆盖.append('<Override PartName="/ppt/slides/slide'+str(序号)+'.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
    内容类型=(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        +''.join(覆盖)+'</Types>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('[Content_Types].xml',内容类型)
        包.writestr('_rels/.rels',写关系('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'))
        包.writestr('ppt/presentation.xml',演示xml)
        包.writestr('ppt/_rels/presentation.xml.rels',写关系(''.join(演示关系)))
        包.writestr('ppt/slideMasters/slideMaster1.xml',主版)
        包.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels',写关系('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'))
        包.writestr('ppt/slideLayouts/slideLayout1.xml',版式)
        包.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels',写关系('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'))
        for 序号,内容 in enumerate(slides,1):
            包.writestr('ppt/slides/slide'+str(序号)+'.xml',内容)
            包.writestr('ppt/slides/_rels/slide'+str(序号)+'.xml.rels',写关系('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'))

def _写odp(文档对象:文档模型,输出路径:str):
    '写出最小可用的 odp'
    页列表=list(文档对象.页)
    if len(页列表)==0:
        页列表=[文档页(())]
    页xml=[]
    for 序号,页 in enumerate(页列表,1):
        段落=''.join('<text:p>'+转义xml(行.文本)+'</text:p>' for 行 in 页.行)
        页xml.append(
            '<draw:page draw:name="page'+str(序号)+'" draw:style-name="dp1" draw:master-page-name="Default">'
            '<draw:frame draw:style-name="gr1" draw:text-style-name="P1" svg:width="24cm" svg:height="16cm" svg:x="2cm" svg:y="2cm">'
            '<draw:text-box>'+段落+'</draw:text-box></draw:frame></draw:page>'
        )
    内容=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.3">'
        '<office:automatic-styles>'
        '<style:style style:name="dp1" style:family="drawing-page"/>'
        '<style:style style:name="gr1" style:family="graphic"><style:graphic-properties draw:stroke="none" draw:fill="none"/></style:style>'
        '<style:style style:name="P1" style:family="paragraph"><style:paragraph-properties fo:text-align="start"/></style:style>'
        '</office:automatic-styles>'
        '<office:body><office:presentation>'+''.join(页xml)+'</office:presentation></office:body></office:document-content>'
    )
    清单=(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
        '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.presentation"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        '</manifest:manifest>'
    )
    with zipfile.ZipFile(输出路径,'w',zipfile.ZIP_DEFLATED) as 包:
        包.writestr('mimetype','application/vnd.oasis.opendocument.presentation',compress_type=zipfile.ZIP_STORED)
        包.writestr('content.xml',内容)
        包.writestr('META-INF/manifest.xml',清单)

def _写纯文本(文档对象:文档模型,输出路径:str):
    '写出每行一段的文本文件'
    行列表=[]
    for 页 in 文档对象.页:
        for 行 in 页.行:
            行列表.append(行.文本)
    with open(输出路径,'w',encoding='utf-8',newline='\n') as 文件:
        文件.write('\n'.join(行列表)+'\n')

def _写csv(工作簿对象:工作簿,工作表名:str|None,输出路径:str):
    '把指定工作表导出为 CSV，多表时必须指明表名'
    可见表=[表 for 表 in 工作簿对象.工作表 if 表.可见]
    if 工作表名 is not None:
        命中=None
        for 表 in 工作簿对象.工作表:
            if 表.名称==工作表名:
                命中=表
                break
        if 命中 is None:
            raise 转换错误('invalid-document','找不到工作表：'+工作表名)
        表=命中
    elif len(可见表)==1:
        表=可见表[0]
    elif len(可见表)==0:
        raise 转换错误('invalid-document','工作簿中没有可见工作表。')
    else:
        raise 转换错误('invalid-document','工作簿有多张工作表，导出 CSV 时必须指定工作表名。')
    映射={格.行*100000+格.列:格.值 for 格 in 表.单元格}
    with open(输出路径,'w',encoding='utf-8',newline='') as 文件:
        写手=csv.writer(文件)
        for 行 in range(表.行数):
            行值=[_值转文本(映射.get(行*100000+列)) for 列 in range(表.列数)]
            if any(值!='' for 值 in 行值):
                写手.writerow(行值)

################################ 公式重算 ################################

_引用语法=re.compile(r'\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?')

class _公式求值器:
    '递归下降计算工作簿中的常用公式'
    def __init__(自身,表:工作表):
        自身.表=表
        自身.映射={}
        for 格 in 表.单元格:
            自身.映射[_拼地址(格.行,格.列)]=格
        自身.缓存值={}
        自身.求值中=set()

    def 单元格值(自身,地址:str)->object:
        '按地址取单元格值，有公式则递归计算'
        键=地址.upper()
        if 键 in 自身.缓存值:
            return 自身.缓存值[键]
        格=自身.映射.get(键)
        if 格 is None:
            return None
        if 格.公式 is None:
            return 格.值
        if 键 in 自身.求值中:
            return '#循环引用'
        自身.求值中.add(键)
        结果=自身.计算(格.公式)
        自身.求值中.discard(键)
        自身.缓存值[键]=结果
        return 结果

    def 计算(自身,公式:str)->object:
        '计算一条以等号开头的公式'
        文本=公式.strip()
        if 文本.startswith('='):
            文本=文本[1:]
        文本=_规整公式文本(文本)
        位置=[0]
        try:
            结果=自身.表达式(文本,位置)
            return 结果
        except (ValueError,IndexError,ZeroDivisionError):
            return '#VALUE!'

    def _跳过空白(自身,文本:str,位置:list):
        while 位置[0]<len(文本) and 文本[位置[0]].isspace():
            位置[0]+=1

    def 表达式(自身,文本:str,位置:list)->object:
        '加减层'
        值=自身.乘除层(文本,位置)
        while True:
            自身._跳过空白(文本,位置)
            if 位置[0]>=len(文本):
                break
            符=文本[位置[0]]
            if 符 not in '+-':
                break
            位置[0]+=1
            右值=自身.乘除层(文本,位置)
            if 符=='+':
                if isinstance(值,str) or isinstance(右值,str):
                    值=_值转文本(值)+_值转文本(右值)
                else:
                    值=_文本转数(值)+_文本转数(右值)
            else:
                值=_文本转数(值)-_文本转数(右值)
        return 值

    def 乘除层(自身,文本:str,位置:list)->object:
        '乘除幂层'
        值=自身.一元层(文本,位置)
        while True:
            自身._跳过空白(文本,位置)
            if 位置[0]>=len(文本):
                break
            符=文本[位置[0]]
            if 符 not in '*/^':
                break
            位置[0]+=1
            右值=自身.一元层(文本,位置)
            if 符=='*':
                值=_文本转数(值)*_文本转数(右值)
            elif 符=='/':
                分母=_文本转数(右值)
                if 分母==0:
                    raise ZeroDivisionError()
                值=_文本转数(值)/分母
            else:
                值=_文本转数(值)**_文本转数(右值)
        return 值

    def 一元层(自身,文本:str,位置:list)->object:
        '正负号与百分号'
        自身._跳过空白(文本,位置)
        if 位置[0]<len(文本) and 文本[位置[0]] in '+-':
            符=文本[位置[0]]
            位置[0]+=1
            值=自身.一元层(文本,位置)
            return -_文本转数(值) if 符=='-' else _文本转数(值)
        值=自身.原子(文本,位置)
        自身._跳过空白(文本,位置)
        while 位置[0]<len(文本) and 文本[位置[0]]=='%':
            位置[0]+=1
            值=_文本转数(值)/100
            自身._跳过空白(文本,位置)
        return 值

    def 原子(自身,文本:str,位置:list)->object:
        '数字、字符串、单元格、区域、函数与括号'
        自身._跳过空白(文本,位置)
        if 位置[0]>=len(文本):
            raise ValueError('公式意外结束')
        字=文本[位置[0]]
        if 字=='(':
            位置[0]+=1
            值=自身.表达式(文本,位置)
            自身._跳过空白(文本,位置)
            if 位置[0]<len(文本) and 文本[位置[0]]==')':
                位置[0]+=1
            return 值
        if 字=='"':
            位置[0]+=1
            开始=位置[0]
            while 位置[0]<len(文本) and 文本[位置[0]]!='"':
                位置[0]+=1
            值=文本[开始:位置[0]]
            if 位置[0]<len(文本):
                位置[0]+=1
            return 值
        数字匹配=re.match(r'\d+(?:\.\d+)?(?:[eE][+-]?\d+)?',文本[位置[0]:])
        if 数字匹配 is not None:
            原文=数字匹配.group(0)
            位置[0]+=len(原文)
            return float(原文) if ('.' in 原文 or 'e' in 原文.lower()) else int(原文)
        名匹配=re.match(r'[A-Za-z_][A-Za-z0-9_.]*',文本[位置[0]:])
        if 名匹配 is None:
            raise ValueError('公式有无法识别的字符')
        名字=名匹配.group(0)
        位置[0]+=len(名字)
        自身._跳过空白(文本,位置)
        if 位置[0]<len(文本) and 文本[位置[0]]=='(':
            位置[0]+=1
            参数列表=[]
            while True:
                自身._跳过空白(文本,位置)
                if 位置[0]<len(文本) and 文本[位置[0]]==')':
                    位置[0]+=1
                    break
                参数列表.append(自身.表达式(文本,位置))
                自身._跳过空白(文本,位置)
                if 位置[0]<len(文本) and 文本[位置[0]] in ',;':
                    位置[0]+=1
                    continue
                if 位置[0]<len(文本) and 文本[位置[0]]==')':
                    位置[0]+=1
                break
            return 自身._函数(名字.upper(),参数列表)
        区域匹配=_引用语法.fullmatch(名字)
        if 区域匹配 is not None:
            起列=区域匹配.group(1)
            起行=int(区域匹配.group(2))
            起地址=起列.upper()+str(起行)
            if 区域匹配.group(3) is not None:
                止地址=区域匹配.group(3).upper()+str(区域匹配.group(4))
                起行号,起列号=_拆地址(起地址)
                止行号,止列号=_拆地址(止地址)
                值列表=[]
                for 行 in range(min(起行号,止行号),max(起行号,止行号)+1):
                    for 列 in range(min(起列号,止列号),max(起列号,止列号)+1):
                        值列表.append(自身.单元格值(_拼地址(行,列)))
                return 值列表
            return 自身.单元格值(起地址)
        return 名字

    def _函数(自身,名字:str,参数列表:list)->object:
        '常用聚合与判断函数'
        平铺=[]
        for 参数 in 参数列表:
            if isinstance(参数,list):
                平铺.extend(参数)
            else:
                平铺.append(参数)
        数值=[_文本转数(参数) for 参数 in 平铺 if not isinstance(参数,str) or _是数字文本(参数)]
        if 名字=='SUM':
            return sum(数值)
        if 名字=='AVERAGE':
            return sum(数值)/len(数值) if len(数值)>0 else 0
        if 名字=='MIN':
            return min(数值) if len(数值)>0 else 0
        if 名字=='MAX':
            return max(数值) if len(数值)>0 else 0
        if 名字=='COUNT':
            return len(数值)
        if 名字=='COUNTA':
            return len([参数 for 参数 in 平铺 if 参数 is not None and 参数!=''])
        if 名字=='ABS':
            return abs(_文本转数(参数列表[0])) if len(参数列表)>0 else 0
        if 名字=='ROUND':
            位数=int(_文本转数(参数列表[1])) if len(参数列表)>1 else 0
            return round(_文本转数(参数列表[0]),位数) if len(参数列表)>0 else 0
        if 名字=='IF':
            if len(参数列表)<2:
                return 0
            条件=参数列表[0]
            真值=_文本转数(条件)!=0 if not isinstance(条件,str) else 条件!=''
            if 真值:
                return 参数列表[1]
            return 参数列表[2] if len(参数列表)>2 else False
        if 名字=='CONCATENATE':
            return ''.join(_值转文本(参数) for 参数 in 平铺)
        return '#NAME?'

def _是数字文本(文本:str)->bool:
    '判断字符串能否当作数字参与聚合'
    try:
        float(文本.strip())
        return True
    except ValueError:
        return False

def _规整公式文本(公式:str)->str:
    '把 ODF 的 [.A1] 引用写法换成普通 A1 写法'
    文本=公式
    if 文本.startswith('of:='):
        文本=文本[4:]
    if 文本.startswith('of:'):
        文本=文本[3:]
    文本=re.sub(r'\[\.([A-Za-z]{1,3}\d+):\.([A-Za-z]{1,3}\d+)\]',r'\1:\2',文本)
    文本=re.sub(r'\[\.([A-Za-z]{1,3}\d+)\]',r'\1',文本)
    文本=文本.replace(';',',')
    return 文本

def _重算工作簿(工作簿对象:工作簿)->工作簿:
    '逐个工作簿重算公式并回写缓存值'
    表列表=[]
    for 表 in 工作簿对象.工作表:
        求值器=_公式求值器(表)
        新格列表=[]
        for 格 in 表.单元格:
            if 格.公式 is not None:
                值=求值器.单元格值(格.地址)
                if isinstance(值,float) and 值==int(值) and abs(值)<1e15:
                    值=int(值)
                新格列表.append(单元格(格.地址,格.行,格.列,值,格.公式))
            else:
                新格列表.append(格)
        表列表.append(工作表(表.名称,表.可见,tuple(新格列表),表.行数,表.列数))
    return 工作簿(tuple(表列表))

################################ 转换器 ################################

def _输出扩展名(路径:str)->str:
    '取小写扩展名，没有则返回空串'
    名=os.path.basename(路径)
    if '.' not in 名:
        return ''
    return 名.rsplit('.',1)[1].lower()

def _在范围单元格(区域:str)->tuple:
    '解析 A1:H40 区域，返回起止行列'
    段=区域.split(':')
    起=段[0].strip()
    止=段[-1].strip()
    起行,起列=_拆地址(起)
    if len(段)==1:
        return 起行,起列,起行,起列
    止行,止列=_拆地址(止)
    return min(起行,止行),min(起列,止列),max(起行,止行),max(起列,止列)

class 转换器:
    '纯 Python 文档转换器，接口对齐上游 Converter'
    后端='python'
    def __init__(自身,选项:转换选项|None=None):
        自身.选项=选项 if 选项 is not None else 转换选项()
        自身.已拆除=False

    def _检查可用(自身):
        if 自身.已拆除:
            raise 转换器拆除错误()

    def _读取(自身,输入路径:str)->tuple:
        '读入输入字节并核对大小与扩展名'
        if not os.path.isfile(输入路径):
            raise 转换错误('invalid-document','输入文件不存在：'+输入路径)
        大小=os.path.getsize(输入路径)
        if 大小>自身.选项.最大输入字节:
            raise 转换错误('input-too-large','输入文件超过 '+str(自身.选项.最大输入字节)+' 字节上限。')
        with open(输入路径,'rb') as 文件:
            数据=文件.read()
        扩展=_输出扩展名(输入路径)
        if 扩展 not in 文档族:
            raise 转换错误('unsupported-format','不支持的输入格式：'+扩展)
        return 数据,扩展

    def _检查输出(自身,输出路径:str):
        '输出路径必须不存在，父目录必须已存在'
        if os.path.exists(输出路径):
            raise 转换错误('invalid-output','输出文件已存在：'+输出路径)
        目录=os.path.dirname(os.path.abspath(输出路径))
        if not os.path.isdir(目录):
            raise 转换错误('invalid-output','输出目录不存在：'+目录)

    def _读取模型(自身,数据:bytes,扩展:str):
        '按家族读成文档模型或工作簿'
        族=文档族[扩展]
        if 族=='spreadsheet':
            return _读取工作簿(数据,扩展)
        if 族 in ('text','presentation','pdf'):
            return _读取文档(数据,扩展)
        raise 转换错误('unsupported-format','不支持的输入格式：'+扩展)

    def _打印pdf(自身,模型,输出格式:str,输出路径:str,工作表名:str|None=None) -> 渲染结果:
        '把模型渲染为 PDF 或图片并保存'
        分辨率=自身.选项.最大图像分辨率
        if isinstance(模型,工作簿):
            文档模型对象=_工作簿转文档(模型,工作表名)
        else:
            文档模型对象=模型
        图像列表=_渲染文档(文档模型对象,分辨率)
        if 输出格式=='pdf':
            _写pdf(图像列表,输出路径,分辨率)
        页数=len(模型.页) if isinstance(模型,文档模型) else len(模型.工作表)
        return 渲染结果(自身.后端,(),页数)

    def 渲染(自身,请求:渲染请求,信号:object=None)->渲染结果:
        '把输入文档转换成 PDF'
        自身._检查可用()
        数据,扩展=自身._读取(请求.输入路径)
        if _输出扩展名(请求.输出路径)!='pdf':
            raise 转换错误('invalid-output','渲染输出必须是 PDF。')
        自身._检查输出(请求.输出路径)
        if 扩展=='pdf':
            with open(请求.输出路径,'wb') as 文件:
                文件.write(数据)
            return 渲染结果(自身.后端,(),None)
        模型=自身._读取模型(数据,扩展)
        if isinstance(模型,工作簿):
            返回=自身._打印pdf(模型,'pdf',请求.输出路径)
        else:
            图像列表=_渲染文档(模型,自身.选项.最大图像分辨率)
            _写pdf(图像列表,请求.输出路径,自身.选项.最大图像分辨率)
            返回=渲染结果(自身.后端,(),len(图像列表))
        输出字节数=os.path.getsize(请求.输出路径)
        if 输出字节数>自身.选项.最大输出字节:
            os.remove(请求.输出路径)
            raise 转换错误('output-too-large','输出文件超过 '+str(自身.选项.最大输出字节)+' 字节上限。')
        return 返回

    def 转换(自身,请求:转换请求,信号:object=None)->渲染结果:
        '按输出扩展名转换格式'
        自身._检查可用()
        数据,扩展=自身._读取(请求.输入路径)
        目标=_输出扩展名(请求.输出路径)
        族=文档族[扩展]
        if 族=='pdf':
            raise 转换错误('unsupported-format','PDF 只能作为渲染输入，不能作为转换输入。')
        if 目标 not in 转换矩阵[族]:
            raise 转换错误('unsupported-format','不能把 '+扩展+' 转换为 '+目标+'。')
        自身._检查输出(请求.输出路径)
        模型=自身._读取模型(数据,扩展)
        if 目标=='pdf':
            返回=自身._打印pdf(模型,'pdf',请求.输出路径,请求.工作表)
            return 返回
        if 目标=='txt':
            文档模型对象=_工作簿转文档(模型,请求.工作表) if isinstance(模型,工作簿) else 模型
            _写纯文本(文档模型对象,请求.输出路径)
            return 渲染结果(自身.后端,(),None)
        if 目标=='csv':
            if not isinstance(模型,工作簿):
                raise 转换错误('unsupported-format','只有电子表格可以转换为 CSV。')
            _写csv(模型,请求.工作表,请求.输出路径)
            return 渲染结果(自身.后端,(),None)
        if 目标 in ('docx','odt'):
            文档模型对象=_工作簿转文档(模型,请求.工作表) if isinstance(模型,工作簿) else 模型
            if 目标=='docx':
                _写docx(文档模型对象,请求.输出路径)
            else:
                _写odt(文档模型对象,请求.输出路径)
            return 渲染结果(自身.后端,(),None)
        if 目标 in ('xlsx','ods'):
            if isinstance(模型,工作簿):
                工作簿对象=模型
            else:
                工作簿对象=_文档转工作簿(模型)
            if 目标=='xlsx':
                _写xlsx(工作簿对象,请求.输出路径)
            else:
                _写ods(工作簿对象,请求.输出路径)
            return 渲染结果(自身.后端,(),None)
        if 目标 in ('pptx','odp'):
            文档模型对象=_工作簿转文档(模型,请求.工作表) if isinstance(模型,工作簿) else 模型
            if 目标=='pptx':
                _写pptx(文档模型对象,请求.输出路径)
            else:
                _写odp(文档模型对象,请求.输出路径)
            return 渲染结果(自身.后端,(),None)
        raise 转换错误('unsupported-format','不支持的输出格式：'+目标)

    def 渲染图片(自身,请求:图片请求,信号:object=None)->图片结果:
        '把页面、幻灯片或工作表区域渲染成 PNG 文件'
        自身._检查可用()
        数据,扩展=自身._读取(请求.输入路径)
        if 扩展 not in 图像扩展:
            raise 转换错误('unsupported-format','不支持的图片渲染输入：'+扩展)
        if os.path.exists(请求.输出目录):
            raise 转换错误('invalid-output','输出目录已存在：'+请求.输出目录)
        分辨率=请求.分辨率 if 请求.分辨率 is not None else 自身.选项.最大图像分辨率
        if 分辨率<24 or 分辨率>600:
            raise 转换错误('invalid-document','分辨率必须在 24 到 600 之间。')
        页选择=请求.页码
        模型=自身._读取模型(数据,扩展)
        图像列表=[]  # 序号、图、页、工作表、区域
        总页数=0
        if isinstance(模型,工作簿):
            表列表=[表 for 表 in 模型.工作表 if 表.可见]
            总页数=len(表列表)
            if 请求.工作表 is not None:
                命中=[表 for 表 in 模型.工作表 if 表.名称==请求.工作表]
                if len(命中)==0:
                    raise 转换错误('invalid-document','找不到工作表：'+请求.工作表)
                表列表=命中
            for 表序号,表 in enumerate(表列表,1):
                区域=请求.区域
                行起,列起,行止,列止=0,0,max(表.行数-1,0),max(表.列数-1,0)
                if 区域 is not None:
                    if 请求.工作表 is None:
                        raise 转换错误('invalid-document','指定区域时必须指定工作表。')
                    try:
                        行起,列起,行止,列止=_在范围单元格(区域)
                    except 转换错误:
                        raise
                截断表=工作表(
                    表.名称,表.可见,
                    tuple(格 for 格 in 表.单元格 if 行起<=格.行<=行止 and 列起<=格.列<=列止),
                    行止-行起+1,列止-列起+1,
                )
                页模型=文档页((文本行(表.名称,'heading'),)+tuple(
                    文本行(' | '.join(
                        _值转文本(next((格.值 for 格 in 截断表.单元格 if 格.行==行 and 格.列==列),None))
                        for 列 in range(列起,列止+1)
                    ),'table')
                    for 行 in range(行起,行止+1)
                    if any(格.行==行 for 格 in 截断表.单元格)
                ))
                图列表=_渲染文档(文档模型('',(页模型,)),分辨率)
                for 图序号,图 in enumerate(图列表,1):
                    图像列表.append((len(图像列表)+1,图,None,表.名称,区域))
        else:
            页列表=list(模型.页)
            if 扩展=='pdf' and 请求.页码 is not None:
                页列表=list(模型.页)
            总页数=len(页列表)
            选择=页列表
            if 页选择 is not None and 页选择!='all':
                try:
                    序号列表=[int(项) for 项 in 页选择]
                except (TypeError,ValueError):
                    raise 转换错误('invalid-document','页码必须是整数列表。')
                if len(序号列表)==0 or len(set(序号列表))!=len(序号列表) or any(号<1 or 号>len(页列表) for 号 in 序号列表):
                    raise 转换错误('invalid-document','页码必须互异且在文档页数范围内。')
                选择=[页列表[号-1] for 号 in 序号列表]
            else:
                序号列表=list(range(1,len(页列表)+1))
            if len(选择)>请求.最大图片数:
                raise 转换错误('output-too-large','请求的图片数超过上限 '+str(请求.最大图片数)+'。')
            图全=[]
            for 页序号,页 in zip(序号列表,选择):
                图列表=_渲染文档(文档模型('',(页,)),分辨率)
                for 图 in 图列表:
                    图全.append((页序号,图))
            for 序号,(页序号,图) in enumerate(图全,1):
                图像列表.append((序号,图,页序号,None,None))
        if len(图像列表)>请求.最大图片数:
            raise 转换错误('output-too-large','请求的图片数超过上限 '+str(请求.最大图片数)+'。')
        os.makedirs(请求.输出目录)
        描述列表=[]
        try:
            for 序号,图,页号,表名,区域 in 图像列表:
                宽,高=图.size
                if 宽>请求.最大边长 or 高>请求.最大边长 or 宽*高>请求.最大像素:
                    raise 转换错误('output-too-large','图片尺寸超过上限 '+str(请求.最大边长)+' 像素或 '+str(请求.最大像素)+' 像素总量。')
                文件名='page-'+str(序号)+'.png'
                输出路径=os.path.join(请求.输出目录,文件名)
                图.save(输出路径,'PNG',dpi=(分辨率,分辨率))
                字节数=os.path.getsize(输出路径)
                描述列表.append(图像描述(序号,输出路径,宽,高,字节数,页号,表名,区域,(0.0,0.0,float(页面宽像素),float(页面高像素))))
        except BaseException:
            shutil.rmtree(请求.输出目录,ignore_errors=True)
            raise
        return 图片结果(自身.后端,'pillow',请求.输入路径,hashlib.sha256(数据).hexdigest(),分辨率,总页数,tuple(描述列表),())

    def 重算(自身,请求:转换请求,信号:object=None)->渲染结果:
        '重算工作簿公式并写出新的 xlsx 或 ods'
        自身._检查可用()
        数据,扩展=自身._读取(请求.输入路径)
        if 扩展 not in ('xls','xlsx','ods'):
            raise 转换错误('unsupported-format','重算只接受 xls、xlsx 或 ods 工作簿。')
        目标=_输出扩展名(请求.输出路径)
        if 目标 not in 重算输出:
            raise 转换错误('unsupported-format','重算只能输出 xlsx 或 ods。')
        if os.path.abspath(请求.输入路径)==os.path.abspath(请求.输出路径):
            raise 转换错误('invalid-output','重算输出不能覆盖输入文件。')
        自身._检查输出(请求.输出路径)
        工作簿对象=_读取工作簿(数据,扩展)
        新工作簿=_重算工作簿(工作簿对象)
        if 目标=='xlsx':
            _写xlsx(新工作簿,请求.输出路径)
        else:
            _写ods(新工作簿,请求.输出路径)
        return 渲染结果(自身.后端,(),None)

    def 拆除(自身,信号:object=None):
        '拆除转换器，之后的调用一律拒绝'
        自身.已拆除=True

def _文档转工作簿(文档对象:文档模型)->工作簿:
    '把纯文本或文档模型装进单表工作簿，用于转成表格格式'
    格列表=[]
    行号=0
    for 页 in 文档对象.页:
        for 行 in 页.行:
            格列表.append(单元格(_拼地址(行号,0),行号,0,行.文本,None))
            行号+=1
    if 行号==0:
        行号=1
    return 工作簿((工作表('Sheet1',True,tuple(格列表),行号,1),))

def 创建转换器(选项:转换选项|None=None)->转换器:
    '对齐 createConverter(options)，返回纯 Python 转换器'
    return 转换器(选项)
