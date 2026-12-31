'''审阅视图的形状与逐项读取。读取混入 审阅标签。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from .异常 import 文件产出错误
lazy from .改动 import (
    已改文件条目,已改文件网址,改动对比网址,改动摘要网址,解析改动审阅地址,读改动摘要,
)
lazy from .审阅存储 import 读审阅桶,审阅桶,审阅状态
lazy from .样式_审阅标签 import 样式模块

__all__=[
    '审阅标签读取','审阅视图','分组','计算审阅计数',
]


@数据类(frozen=True)
class 审阅视图:
    '''审阅页这一轮要画什么。
    文件为 None 表示摘要还没有可选的条目；
    摘要态是 loading、missing 或 ready；
    对比态与阶段来自各自的读取状态；
    可原生要求宿主可用且这一份没被标成 nativeUnavailable。'''
    页签记录:dict
    签标识:object
    坐标:object
    会话标识:object
    目录:str|None
    摘要态:str
    文件表:tuple
    文件:object
    下标:int
    查看状态:object
    宿主:object
    对比态:object
    阶段:object
    可原生:bool
    左右:bool
    换行:bool


def 分组(数:object)->str:
    '按 en-US 给行数加千分位'
    return format(int(数),',')


def 计算审阅计数(文件:已改文件条目)->list:
    '一个文件的二进制、过大，或增减行数'
    if 文件.二进制 is True:
        return [span({'data-dsh-css':样式模块,'class':'label'},'二进制')]
    if 文件.过大 is True:
        return [span({'data-dsh-css':样式模块,'class':'label'},'过大')]
    return [
        span({'data-dsh-css':样式模块,'class':'added'},
            '+'+str(分组(文件.增加))),
        span({'data-dsh-css':样式模块,'class':'deleted'},
            '-'+str(分组(文件.删除))),
    ]


class 审阅标签读取:
    '把标签、摘要、存储与打开状态读成一份视图。混入 审阅标签'

    def 读视图(自身)->审阅视图:
        '''把标签、摘要、存储与打开状态读成一份视图。
        标签不是对象或地址认不出来时抛 文件产出错误，
        摘要、对比与宿主各只请一次读取。'''
        属性=自身.属性
        信息=属性['页签'].读()
        签=None
        if type(信息) is dict:
            签=信息.get('tab')
        if type(签) is not dict:
            raise 文件产出错误('ui-deliverables: not a review address ""')
        导航=签.get('navigation')
        if type(导航) is not dict:
            导航={}
        地址=签.get('contentId')
        坐标=解析改动审阅地址(地址)
        if 坐标 is None:
            raise 文件产出错误(
                'ui-deliverables: not a review address "'+str(地址)+'"')
        会话标识=属性.get('sessionId')
        签标识=签.get('id')
        目录=自身.读目录(会话标识)
        摘要=自身.读摘要(会话标识,坐标.序号)
        桶=自身.读桶(签标识,导航)
        宿主=自身.读宿主()
        if 摘要 is None:
            读=自身.取回调('loadChangesSummary')
            if callable(读):
                读(会话标识,坐标.序号)
                摘要=自身.读摘要(会话标识,坐标.序号)
        if 宿主 is None:
            重读=自身.取回调('reloadPresentedHost')
            if callable(重读):
                重读()
                宿主=自身.读宿主()
        文件表=[]
        摘要态='ready'
        if 摘要 is None or 摘要=='loading':
            摘要态='loading'
        elif 摘要=='missing':
            摘要态='missing'
        else:
            规格=读改动摘要(摘要)
            if 规格 is not None:
                for 条目 in 规格.文件表:
                    文件表.append(条目)
        下标=0
        if 桶 is not None and 桶.下标<len(文件表):
            下标=桶.下标
        文件=None
        if len(文件表)>0:
            文件=文件表[下标]
        对比态=None
        阶段=None
        可原生=False
        if 文件 is not None:
            对比态=自身.读对比(会话标识,坐标.序号,下标)
            if 对比态 is None:
                读=自身.取回调('loadChangesDiff')
                if callable(读):
                    读(会话标识,坐标.序号,下标)
                    对比态=自身.读对比(会话标识,坐标.序号,下标)
            阶段=自身.读阶段(会话标识,坐标.序号,下标)
            if type(宿主) is dict:
                可用=宿主.get('available') is True
                可原生=可用 and 阶段!='nativeUnavailable'
        左右=False
        换行=False
        if 桶 is not None:
            左右=桶.左右
            换行=桶.换行
        return 审阅视图(
            页签记录=签,
            签标识=签标识,
            坐标=坐标,
            会话标识=会话标识,
            目录=目录,
            摘要态=摘要态,
            文件表=tuple(文件表),
            文件=文件,
            下标=下标,
            查看状态=桶,
            宿主=宿主,
            对比态=对比态,
            阶段=阶段,
            可原生=可原生,
            左右=左右,
            换行=换行,
        )

    def 取回调(自身,名称:str)->object:
        '份额里的回调，缺席为 None'
        return 自身.属性.get(名称)

    def 读目录(自身,会话标识:object)->str|None:
        '这一会话的 cwd'
        按号=自身.属性['会话面'].list.取快照()['byId']
        会话=按号.get(会话标识)
        if type(会话) is not dict:
            return None
        return 会话.get('cwd')

    def 读摘要(自身,会话标识:object,序号:object)->object:
        '这一轮改动的摘要'
        网址=改动摘要网址(会话标识,序号)
        return 自身.属性['摘要'].读快照().按址.get(网址)

    def 读桶(自身,签标识:object,导航:dict)->审阅桶|None:
        '这张签的查看状态，导航修订变了先采纳导航'
        存储=自身.属性['存储']
        修订=导航.get('revision')

        def 选桶(快照:object)->审阅桶|None:
            '这张签的查看状态'
            if type(快照) is not 审阅状态:
                return None
            return 快照.按签.get(签标识)

        桶=选桶(存储.读快照())
        已采纳=False
        if 桶 is not None:
            已采纳=桶.导航修订==修订
        if 已采纳 is not True:
            下标=自身.导航下标(导航,桶)
            存储.已导航(签标识,修订,下标)
            桶=选桶(存储.读快照())
        return 读审阅桶(桶)

    def 导航下标(自身,导航:dict,桶:审阅桶|None)->int:
        '导航参数里的文件下标，缺席时沿用桶里的'
        参数=导航.get('params')
        if type(参数) is not dict:
            参数={}
        下标=参数.get('index')
        if type(下标) is int and 下标>=0:
            return 下标
        if 桶 is not None:
            return 桶.下标
        return 0

    def 读对比(自身,会话标识:object,序号:object,下标:object)->object:
        '选中文件的对比'
        网址=改动对比网址(会话标识,序号,下标)
        return 自身.属性['对比'].读快照().按址.get(网址)

    def 读阶段(自身,会话标识:object,序号:object,下标:object)->object:
        '选中文件的打开阶段'
        网址=已改文件网址(会话标识,序号,下标)
        return 自身.属性['打开器'].读快照().按址.get(网址)

    def 读宿主(自身)->object:
        '桌面元数据，读不到时是 error'
        return 自身.属性['打开器'].读宿主快照().桌面元数据
