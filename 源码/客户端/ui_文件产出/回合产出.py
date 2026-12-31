'一轮里产出的文件、已呈现文件和改动宣告'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .异常 import 文件产出错误
lazy from .改动 import 是否改动事件
lazy from .已呈现 import 是否已呈现数据,读已呈现文件,路径末段

__all__=[
    '收口产出','选出产出文件','交付物定义','收口改动','收口已呈现',
    '路径末段','产出文件提及',
]


def 收口产出(数据:object,序号:object=None)->list:
    '按首次出现顺序。没写过则为空。序号缺省不过滤更晚结算'
    if 数据 is None:
        return []
    if 序号 is None:
        序号=float('inf')
    路径表=[]
    见过=set()
    for 产出 in 数据['produced']:
        if 产出['seq']>序号 or 产出['path'] in 见过:
            continue
        见过.add(产出['path'])
        路径表.append(产出['path'])
    return 路径表


def 选出产出文件(所有者:dict)->list|None:
    '没有产出则 None'
    数据=所有者['turn']['data']
    交付=数据.get('deliverables')
    路径表=收口产出(交付,所有者['seq'])
    if len(路径表)==0:
        return None
    return 路径表


def 匹配(事件:dict)->dict|None:
    'turn/start 开节点。调用、已呈现、改动和追加的工具结果是更新'
    类型=事件['type']
    if 类型=='turn/start':
        return {'id':str(事件['data']['turn']),'role':'start'}
    if 类型=='tool/call':
        return {'id':str(事件['data']['turn']),'role':'update'}
    if 类型=='deliverables/presented':
        if 是否已呈现数据(事件['data']):
            return {'id':str(事件['data']['turn']),'role':'update'}
        return None
    if 类型=='workspace/changes':
        if 是否改动事件(事件['data']):
            return {'id':str(事件['data']['turn']),'role':'update'}
        return None
    if 类型=='tool/result' and 事件.get('surfaceOp')=='append':
        return {'id':str(事件['data']['turn']),'role':'update'}
    return None


def 起始(上下文:object,匹配结果:dict)->dict:
    '开节点必须是 turn/start'
    if 匹配结果['event']['type']!='turn/start':
        raise 文件产出错误('deliverables start requires turn/start')
    return {
        'turn':匹配结果['event']['data']['turn'],
        'calls':{},
        'produced':[],
    }


def 更新(上下文:dict,匹配结果:dict)->dict:
    '调用记下变更路径。成功结果追加。已呈现和改动写入'
    状态=上下文['state']
    事件=匹配结果['event']
    类型=事件['type']
    #改动宣告只记事件序号，摘要在界面读取时才拉
    if 类型=='workspace/changes':
        return {**状态,'changes':{'seq':事件['seq']}}
    #已呈现：每条合法文件带上事件序号与表内下标
    if 类型=='deliverables/presented':
        文件表=事件['data']['files']
        序号=事件['seq']
        已呈现=[]
        for 下标,项 in enumerate(文件表):
            文件=读已呈现文件(项)
            if 文件 is not None:
                已呈现.append({
                    'path':文件.路径,
                    'description':文件.说明,
                    'seq':序号,
                    'index':下标,
                })
        if len(已呈现)==0:
            return 状态
        原有=状态.get('presented')
        if 原有 is None:
            原有=[]
        return {**状态,'presented':[*原有,*已呈现]}
    #工具调用：从参数里认出会写文件的调用，记下它打算写的路径
    if 类型=='tool/call':
        调用=dict(状态['calls'])
        名=事件['data']['name']
        变更=None
        try:
            参数=json.loads(事件['data']['arguments'])
        except Exception:
            参数=None
        if type(参数) is dict:
            路径=None
            if 名=='write':
                内容=参数.get('content')
                if type(内容) is str:
                    路径=参数.get('file_path')
            elif 名=='edit':
                旧文=参数.get('old_string')
                新文=参数.get('new_string')
                合法=type(旧文) is str and len(旧文)>0
                if 合法 and type(新文) is not str:
                    合法=False
                if 合法 and 旧文==新文:
                    合法=False
                if 合法 and 'replace_all' in 参数:
                    if type(参数['replace_all']) is not bool:
                        合法=False
                if 合法:
                    路径=参数.get('file_path')
            elif 名=='str_replace_editor':
                命令=参数.get('command')
                编辑路径=参数.get('path')
                if 命令=='create':
                    正文=参数.get('file_text')
                    if type(正文) is str:
                        路径=编辑路径
                elif 命令=='str_replace':
                    旧串=参数.get('old_str')
                    新串=参数.get('new_str')
                    合法=type(旧串) is str and len(旧串)>0
                    if 合法 and 'new_str' in 参数:
                        if type(新串) is not str:
                            合法=False
                    if 合法:
                        路径=编辑路径
                elif 命令=='insert':
                    行号=参数.get('insert_line')
                    新串=参数.get('new_str')
                    位置合法=type(行号) is int and 行号>=0
                    if 位置合法 and type(新串) is str:
                        路径=编辑路径
            变更=None
            if type(路径) is str and len(路径.strip())>0:
                变更=路径
        调用[str(事件['data']['callId'])]=变更
        return {**状态,'calls':调用}
    if 类型!='tool/result':
        return 状态
    #工具结果：失败的调用不算产出
    if 事件['data']['message']['isError'] is True:
        return 状态
    调用标识=str(事件['data']['message']['source']['callId'])
    if 调用标识 not in 状态['calls']:
        return 状态
    参数路径=状态['calls'][调用标识]
    if 参数路径 is None:
        return 状态
    #结果自带的绝对路径优先，否则用参数里的路径
    元数据=事件['data'].get('meta')
    结果路径=None
    if type(元数据) is not dict or 'path' not in 元数据:
        结果路径=参数路径
    elif type(元数据['path']) is str and 工作区路径工具.是否绝对工作区路径(元数据['path']):
        结果路径=元数据['path']
    elif 工作区路径工具.是否绝对工作区路径(参数路径):
        结果路径=参数路径
    if 结果路径 is None:
        return 状态
    记下={'seq':事件['seq'],'path':结果路径}
    if 结果路径!=参数路径:
        记下['argumentPath']=参数路径
    return {**状态,'produced':[*状态['produced'],记下]}


def 建位置数据(上下文:dict,范围:object,先前:object=None)->dict|None:
    '非回合范围或尚无状态则 None。未变则复用先前'
    状态=上下文.get('state')
    if 范围!='turn' or 状态 is None:
        return None
    if type(先前) is dict and 'kind' in 先前:
        if 先前['kind']=='turn':
            if 先前['turn']==状态['turn'] and 先前['key']=='deliverables':
                原值=先前['value']
                if type(原值) is dict:
                    原产出=原值.get('produced')
                    原呈现=原值.get('presented')
                    原改动=原值.get('changes')
                    现呈现=状态.get('presented')
                    现改动=状态.get('changes')
                    if 原产出 is 状态['produced']:
                        if 原呈现 is 现呈现 and 原改动 is 现改动:
                            return 先前
    值={'produced':状态['produced']}
    if 状态.get('presented') is not None:
        值['presented']=状态['presented']
    if 状态.get('changes') is not None:
        值['changes']=状态['changes']
    return {
        'kind':'turn',
        'turn':状态['turn'],
        'key':'deliverables',
        'value':值,
    }


交付物定义={
    'kind':'deliverables',
    'match':匹配,
    'start':起始,
    'update':更新,
    'buildLocationData':建位置数据,
}


def 收口改动(所有者:dict)->object|None:
    '宿主没记录则为 None'
    数据=所有者['turn']['data']
    交付=数据.get('deliverables')
    if type(交付) is not dict:
        return None
    return 交付.get('changes')


def 收口已呈现(所有者:dict)->list:
    '收口回复之前，每个路径留最后一次声明'
    数据=所有者['turn']['data']
    已呈现=[]
    交付=数据.get('deliverables')
    if type(交付) is dict:
        原文=交付.get('presented')
        if type(原文) is list:
            已呈现=原文
    按路径={}
    for 文件 in 已呈现:
        if 文件['seq']<所有者['seq']:
            按路径[文件['path']]=文件
    return list(按路径.values())


def 产出文件提及(路径表:list,打开文件:可调用,标签:可调用,操作:list|None=None)->dict:
    '行内代码对上唯一路径才可打开'
    if 操作 is None:
        操作=[]

    def 解析(值:object)->dict|None:
        '精确路径或末段只能对上一个目标'
        命中=set()
        for 路径 in 路径表:
            if 路径==值 or 路径末段(路径)==值:
                命中.add(路径)
        for 一项 in 操作:
            if 'argumentPath' in 一项 and 一项['argumentPath']==值:
                命中.add(一项['path'])
        if len(命中)!=1:
            return None
        路径=next(iter(命中))

        def 打开():
            '交给聊天视图打开这个路径'
            打开文件(路径)

        return {'open':打开,'label':标签(路径),'title':路径}

    return {'resolve':解析}
