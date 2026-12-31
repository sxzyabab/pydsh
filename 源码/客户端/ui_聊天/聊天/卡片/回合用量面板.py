'''回合用量面板：图标行上的用量胶囊，点开后在正文里弹出明细'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,dd,div,dl,dt,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 锚名工具,摆位规格
lazy from .令牌格式 import 令牌格式
lazy from ..样式_回合用量面板 import 样式模块,所有样式 as 用量样式
lazy from ..样式_统计对话框 import 所有样式 as 对话框样式

__all__=[
    '回合用量面板',
    '用量行','用量规格','用量规格读取','所有样式',
]

所有样式=[*用量样式,*对话框样式]


class 用量规格读取:
    '回合用量份额的归一'
    @staticmethod
    def 紧凑计数(值:int|float)->str:
        '紧凑数字再套上 tok'
        return 令牌格式.格式化令牌(值)+' tok'

    @staticmethod
    def 精确计数(值:object)->str:
        '精确分组再套上 tok'
        return 令牌格式.格式化精确令牌(值)+' tok'

    @staticmethod
    def 读用量规格(属性:dict)->用量规格:
        '份额只在这里读一次，渲染只读字段'
        #总量、输出和未缓存先收成整数，缺席按零
        用量=属性['usage'] if 'usage' in 属性 and type(属性['usage']) is dict else {}
        原总=用量['totalTokens'] if 'totalTokens' in 用量 else None
        原出=用量['outputTokens'] if 'outputTokens' in 用量 else None
        总=int(原总) if type(原总) is int or type(原总) is float else 0
        出=int(原出) if type(原出) is int or type(原出) is float else 0
        原未缓存=用量['uncachedInputTokens'] if 'uncachedInputTokens' in 用量 else None
        未缓存=(
            int(原未缓存)
            if type(原未缓存) is int or type(原未缓存) is float
            else 0
        )
        #有缓存读取才算命中率，分母是总量减去输出
        缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
        缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
        推理=用量['reasoningTokens'] if 'reasoningTokens' in 用量 else None
        缓存=None
        if 缓存读 is not None:
            缓存=令牌格式.格式化缓存命中百分比(缓存读,总-出,1)

        #路线按提供方/模型拼成一行
        原路线=用量['routes'] if 'routes' in 用量 else None
        线路=[]
        if type(原路线) is list:
            for 条 in 原路线:
                if type(条) is not dict:
                    continue
                提供=条['provider'] if 'provider' in 条 else None
                模型=条['model'] if 'model' in 条 else None
                线路.append(str(提供)+'/'+str(模型))
        路线=', '.join(线路)
        #有值才增行；推理记在输出的备注里
        行=[]
        if 路线!='':
            行.append(用量行(名称='提供方 / 模型',展示文字=路线,类名='route'))
        if 缓存 is not None:
            行.append(用量行(名称='缓存命中',展示文字=str(缓存)+'%'))
        行.append(用量行(名称='未缓存输入',展示文字=用量规格读取.精确计数(未缓存)))
        if 缓存读 is not None:
            行.append(用量行(名称='缓存读取',展示文字=用量规格读取.精确计数(缓存读)))
        if 缓存写 is not None:
            行.append(用量行(名称='缓存写入',展示文字=用量规格读取.精确计数(缓存写)))
        备注=None
        if 推理 is not None:
            备注='（其中推理 '+用量规格读取.精确计数(推理)+'）'
        行.append(用量行(名称='输出',展示文字=用量规格读取.精确计数(出),备注=备注))
        return 用量规格(
            总量=用量规格读取.紧凑计数(总),
            精确总量=用量规格读取.精确计数(总),
            路线=路线,
            缓存=缓存,
            行表=tuple(行),
        )


@数据类(frozen=True)
class 用量行:
    '明细表的一行。类名与备注缺席时为空'
    名称:str=''
    展示文字:str=''
    类名:object=None
    备注:object=None


@数据类(frozen=True)
class 用量规格:
    '非记录 usage 按零。routes 非列表无提供方。cacheRead 缺席无命中率。cacheWrite、reasoning 缺席不增行。'
    总量:str='0 tok'
    精确总量:str='0 tok'
    路线:str=''
    缓存:object=None
    行表:tuple=()


class 回合用量面板(组件):
    '图标行上的用量胶囊。点开后在正文里弹出明细'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开关留到实例上。锚名一次定下，跨轮不变'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.锚名=锚名工具.新锚名('usage')

    def 渲染(自身)->object:
        '触发器留在行里，打开时才挂明细。位置由 CSS 锚点算，不量尺寸'
        规格=用量规格读取.读用量规格(自身.属性)
        钮=button({
            'type':'button',
            'class':'trigger',
            'data-dsh-css':样式模块,
            'aria-haspopup':'dialog',
            'aria-expanded':'true' if 自身.打开 else 'false',
            'aria-label':'用量 '+规格.总量,
            '被点击时':自身.切换,
        },
            具名图标.数据16({}),
            span({'class':'label','data-dsh-css':样式模块},
                text('用量 '+规格.总量)))
        属性={'class':'root','data-dsh-css':样式模块,'style':'anchor-name:'+自身.锚名}
        if not 自身.打开:
            return span(属性,钮)
        return span(属性,钮,自身.计算面板(规格))

    def 计算面板(自身,规格:用量规格)->object:
        '标题、分隔线与明细表'
        题子=[
            具名图标.数据16({}),
            span({'class':'titleLabel','data-dsh-css':样式模块},
                text('本轮用量')),
            span({'class':'titleValue','data-dsh-css':样式模块},
                text(规格.精确总量)),
        ]
        #备注接在数值后，只有带类名的行才挂样式
        表子=[]
        for 行 in 规格.行表:
            表子.append(dt({},text(行.名称)))
            值子=[text(行.展示文字)]
            if 行.备注 is not None:
                值子.append(span({
                    'class':'reasoning',
                    'data-dsh-css':样式模块,
                },text(行.备注)))
            dd属性={}
            if 行.类名 is not None:
                dd属性['class']=行.类名
                dd属性['data-dsh-css']=样式模块
            表子.append(dd(dd属性,*值子))
        #锚点把面板放在触发器上方
        return div({
            'class':'panel',
            'data-dsh-css':样式模块,
            'role':'dialog',
            'aria-label':'本轮用量',
        },
            div({'class':'title','data-dsh-css':样式模块},*题子),
            div({
                'class':'titleRule',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            }),
            dl({
                'class':'details',
                'data-dsh-css':样式模块,
                'data-turn-usage-details':'',
            },*表子),样式=摆位规格(
                锚点侧='top',对齐='center').定位样式(自身.锚名))

    def 切换(自身,事件:object=None):
        '开关明细'
        自身.打开=not 自身.打开
        自身.刷新()
