'Json树的数据形状与纯格式化：外部值只归一一次，渲染只读字段'
import json#序列化
from dataclasses import dataclass as 数据类,field as 字段
from ....基础设施.通用工具 import 紧凑json编码

__all__=[
    '对象预览上限','数组预览上限','预览深度上限',
    '可展开值','列出条目','括号对','原始预览','预览值','叶子值',
    '字段文','路径标识','格式路径','复制文本','值复制菜单项','对象复制菜单项',
    '预览文','值文字',
    '结构化值','结构化行','结构化树节点','结构化树规格',
    '读结构化值','读结构化树规格','读顶层展开',
]

对象预览上限=4#对象折叠预览键数
数组预览上限=5#数组折叠预览项数
预览深度上限=2


def 可展开值(值):
    '排除 None 与非容器'
    if 值 is None:
        return False
    if type(值) is dict or type(值) is list or type(值) is tuple:
        return True
    return False


def 列出条目(值):
    '数组下标作键；对象取键'
    if type(值) is list or type(值) is tuple:
        条目=[]
        下标=0
        for 项 in 值:
            条目.append((str(下标),项))
            下标=下标+1
        return 条目
    if type(值) is dict:
        条目=[]
        for 键 in 值.keys():
            条目.append((键,值[键]))
        return 条目
    return []


def 括号对(值):
    '数组 []，对象 {}'
    if type(值) is list or type(值) is tuple:
        return ('[',']')
    return ('{','}')


@数据类(frozen=True)
class 预览节点:
    '折叠预览的一片。种类为 preview 时用开括号、闭括号和部件，其余用文字'
    种类:str
    文字:str=''
    开括号:str=''
    闭括号:str=''
    部件:list=字段(default_factory=list)


def 原始预览(值):
    '结构化叶子视图'
    if 值 is None:
        return 预览节点(种类='keyword',文字='null')
    if type(值) is str:
        return 预览节点(种类='string',文字=紧凑json编码(值))
    if type(值) is bool:
        return 预览节点(种类='keyword',文字='true' if 值 else 'false')
    if type(值) is int or type(值) is float:
        return 预览节点(种类='number',文字=str(值))
    if type(值) is bytes:
        return 预览节点(种类='other',文字=repr(值))
    return 预览节点(种类='other',文字=str(值))


def 预览值(值,深度):
    '深度触顶则省略'
    if 可展开值(值) is False:
        return 原始预览(值)
    是数组=type(值) is list or type(值) is tuple
    项列表=列出条目(值)
    if 是数组:
        上限=数组预览上限
    else:
        上限=对象预览上限
    开,闭=括号对(值)
    if 深度>=预览深度上限:
        return 预览节点(种类='preview',开括号=开,闭括号=闭,
            部件=[预览节点(种类='ellipsis',文字='…')])
    部件=[]
    下标=0
    for 键,项 in 项列表[:上限]:
        if 下标>0:
            部件.append(预览节点(种类='punct',文字=', '))
        if 是数组 is False:
            部件.append(预览节点(种类='previewProperty',文字=键))
            部件.append(预览节点(种类='punct',文字=': '))
        部件.append(预览值(项,深度+1))
        下标=下标+1
    if len(项列表)>上限:
        部件.append(预览节点(种类='ellipsis',文字=', …'))
    return 预览节点(种类='preview',开括号=开,闭括号=闭,部件=部件)


def 叶子值(值):
    '展开行叶子'
    if 值 is None:
        return 预览节点(种类='keyword',文字='null')
    if type(值) is str:
        return 预览节点(种类='string',文字=紧凑json编码(值))
    if type(值) is bool:
        return 预览节点(种类='keyword',文字='true' if 值 else 'false')
    if type(值) is int or type(值) is float:
        return 预览节点(种类='number',文字=str(值))
    return 预览节点(种类='other',文字=str(值))


def 字段文(字段):
    '空键显示为引号空'
    return '""' if 字段=='' else 字段


def 路径标识(路径):
    '数字与字符串分段'
    段列表=[]
    for 段 in 路径:
        if type(段) is int:
            段列表.append('n'+str(段))
        else:
            文=str(段)
            段列表.append('s'+str(len(文))+':'+文)
    return '/'.join(段列表)


def 格式路径(路径):
    '$ 起；合法标识符用点，否则下标'
    结果='$'
    for 段 in 路径:
        if type(段) is int:
            结果+='['+str(段)+']'
        elif type(段) is str and 段 and (段[0].isalpha() or 段[0] in '_$'):
            if all(c.isalnum() or c in '_$' for c in 段):
                结果+='.'+段
            else:
                结果+='['+紧凑json编码(段)+']'
        else:
            结果+='['+紧凑json编码(段)+']'
    return 结果


def 复制文本(目标,模式):
    'path/prettyJson/json/value。目标是一行归一结果'
    if 模式=='path':
        return 格式路径(目标.路径)
    原值=目标.值.原始
    if 模式=='prettyJson':
        return json.dumps(
            原值,ensure_ascii=False,separators=(',',':'),
            allow_nan=False,indent=2,
        )
    if 模式=='json':
        return 紧凑json编码(原值)
    if type(原值) is str:
        return 原值
    if 原值 is None:
        return 'null'
    return 紧凑json编码(原值)


def 值复制菜单项():
    'value/json/path'
    return [
        {'id':'value','label':'复制值'},
        {'id':'json','label':'复制 JSON'},
        {'id':'path','label':'复制属性路径'},
    ]


def 对象复制菜单项():
    'prettyJson/json/path'
    return [
        {'id':'prettyJson','label':'复制格式化 JSON'},
        {'id':'json','label':'复制紧凑 JSON'},
        {'id':'path','label':'复制属性路径'},
    ]


def 预览文(节点):
    '预览收成一段文字'
    if 节点.种类=='preview':
        中=''.join(预览文(部) for 部 in 节点.部件)
        return 节点.开括号+中+节点.闭括号
    return 节点.文字


def 值文字(节点):
    '这一行值的位置该显示什么。只读归一字段'
    值=节点.节点值
    if 值.可展开 is False:
        return 值.文字
    if len(值.条目)==0:
        return 值.文字
    if 节点.已展开 is False:
        return 值.预览
    return 值.开括号


@数据类(frozen=True)
class 结构化值:
    '归一后的一个 JSON 值。原始是外部对象，只给复制用'
    种类:str=''#string、number、keyword、other、preview，样式按它上色
    文字:str=''#叶子文字或空容器的括号对
    开括号:str=''
    闭括号:str=''
    条目:tuple=()#结构化行
    是数组:bool=False
    是容器:bool=False#dict、list、tuple 都算
    可展开:bool=False#容器且有条目
    预览:str=''
    原始:object=None


@数据类(frozen=True)
class 结构化行:
    '容器里的一项。路径键进路径，字段是显示文字'
    路径键:object
    字段:str
    条目值:结构化值


@数据类(frozen=True)
class 结构化树节点:
    '一行。字段为 None 是整份数据那一行；末项只决定逗号'
    节点值:结构化值
    字段:str|None=None
    路径:tuple=()
    末项:bool=True
    已展开:bool=False


@数据类(frozen=True)
class 结构化树规格:
    '一轮 JSON 树的只读形状。数据缺席是 None'
    数据:结构化值|None=None
    顶层展开:bool=True
    可复制:bool=True
    标签:str='JSON'
    附加类:str|None=None


def 读结构化值(值):
    '把外部值归一。dict、list、tuple 才展开，其余是叶子'
    if 值 is None:
        return 结构化值(种类='keyword',文字='null',原始=None)
    类型=type(值)
    #走到容器时逐项递归
    if 类型 is dict or 类型 is list or 类型 is tuple:
        是数组=类型 is not dict
        条目=[]
        if 是数组:
            下标=0
            for 项 in 值:
                条目.append(结构化行(
                    路径键=下标,
                    字段=str(下标),
                    条目值=读结构化值(项),
                ))
                下标=下标+1
        else:
            for 键 in 值.keys():
                条目.append(结构化行(
                    路径键=键,
                    字段=str(键),
                    条目值=读结构化值(值[键]),
                ))
        开,闭=括号对(值)
        return 结构化值(
            种类='preview',
            文字=开+闭,
            开括号=开,
            闭括号=闭,
            条目=tuple(条目),
            是数组=是数组,
            是容器=True,
            可展开=len(条目)>0,
            预览=预览文(预览值(值,0)),
            原始=值,
        )
    #走到叶子时只留文字
    if 类型 is str:
        return 结构化值(种类='string',文字=叶子值(值).文字,原始=值)
    if 类型 is bool:
        return 结构化值(
            种类='keyword',
            文字='true' if 值 else 'false',
            原始=值,
        )
    if 类型 is int or 类型 is float:
        return 结构化值(种类='number',文字=str(值),原始=值)
    return 结构化值(种类='other',文字=str(值),原始=值)


def 读顶层展开(属性):
    '缺省展开；只有明确的 False 算收起'
    return 属性.get('expandTopLevel',True) is not False


def 读结构化树规格(属性):
    '外部份额只在这里读一次。标签与开关都归一成字段'
    if type(属性) is not dict:
        raise TypeError('Json树份额必须是 dict')
    数据=属性.get('data')
    if 数据 is not None:
        数据=读结构化值(数据)
    可复制=属性.get('copyable') is not False
    原标签=属性.get('label')
    标签='JSON' if 原标签 is None else str(原标签)
    原类=属性.get('class')
    附加类=原类 if type(原类) is str and 原类!='' else None
    return 结构化树规格(
        数据=数据,
        顶层展开=读顶层展开(属性),
        可复制=可复制,
        标签=标签,
        附加类=附加类,
    )
