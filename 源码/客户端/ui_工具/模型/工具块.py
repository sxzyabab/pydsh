'''外部工具块的读取入口。

线协议形状与已记录结果都只在这里归一，模型层与行层都从这里取用。
'''
import json
from ....工具 import 工作区路径

__all__=[
    '解析JSON','是记录','首行文本','解析工具调用','单结果文本','结果文本',
    '已记录绝对路径',
]


def 解析JSON(文本):
    '非法 JSON 给 None。外部线协议的校验点'
    if type(文本) is not str:
        return None
    try:
        return json.loads(文本)
    except json.JSONDecodeError:
        return None


def 是记录(值):
    'JSON 对象'
    return type(值) is dict


def 首行文本(文):
    '无换行则全文'
    位置=文.find('\n')
    if 位置==-1:
        return 文
    return 文[:位置]


def 解析工具调用(块):
    '''工具名与对象参数，键名是上游协议原文。

    准备中、调用头缺失或参数不是 JSON 对象时给 None。
    这是外部记录的判形状，缺席就是缺席，不当异常。
    调用方拿到结果直接读字段。'''
    if 'kind' not in 块 and 块.get('phase')=='preparing':
        return None
    调用=块['call'] if 'kind' in 块 else 块
    if type(调用) is not dict:
        return None
    名称=调用.get('name')
    if type(名称) is not str:
        return None
    参数=解析JSON(调用.get('argsRaw'))
    if type(参数) is not dict:
        return None
    return {'name':名称,'args':参数}


def 单结果文本(块):
    '已结算结果恰有一块文本时返回该文本，其余布局为 None'
    内容=块['content']
    if len(内容)!=1:
        return None
    仅有=内容[0]
    if 是记录(仅有) and 仅有.get('type')=='text':
        return 仅有.get('text')
    return None


def 结果文本(节点,图像文本=None):
    '''把已结算结果的内容块拍成显示文本。

    文本块原样，图像块交给 图像文本（缺席时按 JSON），其余块格式化成 JSON。
    内容为空而带结构化错误时，用 name: code 一行。
    上一块不以换行结尾时补一个换行，与上游一致。'''
    段=[]
    for 内容块 in 节点['content']:
        if 是记录(内容块) and 内容块.get('type')=='text':
            文本=内容块.get('text')
            段.append(文本 if type(文本) is str else '')
            continue
        图像=None
        if 是记录(内容块) and 内容块.get('type')=='image' and 图像文本 is not None:
            图像=图像文本(内容块.get('attachment'))
        段.append(图像 if 图像 is not None else json.dumps(
            内容块,ensure_ascii=False,indent=2))
    错误=节点.get('error')
    if len(段)==0 and 错误 is not None:
        段.append(str(错误.get('name'))+': '+str(错误.get('code')))
    文本=''
    for 序号,一段 in enumerate(段):
        if 序号>0 and not 文本.endswith('\n'):
            文本=文本+'\n'
        文本=文本+一段
    return 文本


def 已记录绝对路径(元数据,字段):
    '从结果元数据读绝对 path 或 cwd。旧记录或畸形时没有'
    if type(元数据) is not dict:
        return None
    值=元数据.get(字段)
    if type(值) is str and 工作区路径.是否绝对工作区路径(值):
        return 值
    return None
