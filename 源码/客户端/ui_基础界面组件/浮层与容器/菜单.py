'业主控 open 的菜单、分组标题的粘性观察与菜单查询的按名排序'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,span,元素
lazy from ..组件 import 组件
lazy from ...样式工具 import 页面样式工具
lazy from ..品牌与图标.图标与画稿 import 材料图标
lazy from ..样式_菜单 import 样式模块,所有样式
lazy from ..样式_菜单组 import 样式模块 as 菜单组样式模块,所有样式 as 菜单组样式表
lazy from .菜单表面 import 菜单表面,菜单规格,菜单条目

__all__=[
    '菜单','粘性观察器','名次匹配',
    '菜单组样式模块','菜单组样式表',
]

无匹配=float('-inf')


@数据类(frozen=True)
class 名次匹配:
    '查询命中的原项、源序、是否前缀和分数'
    原项:object
    源序:int
    前缀:bool
    分数:object

    @staticmethod
    def 边界加分(名称:str,下标:int)->int:
        '名称起点与分隔符边界的额外权重'
        if 下标==0:
            return 8
        前=名称[下标-1]
        if 前=='-' or 前=='_':
            return 8
        return 0

    @classmethod
    def 对齐分(类,名称:str,查询:str)->int|float|None:
        '最强有序子序列对齐分。查询不是名称子序列时返回 None'
        if len(查询)>len(名称):
            return None
        #首字符先落在名称上
        上一=[无匹配]*len(名称)
        首=查询[0]
        序=0
        while 序<len(名称):
            if 名称[序]==首:
                上一[序]=1+类.边界加分(名称,序)-序
            序+=1
        #后面的字符沿相邻或隔开的落点累分
        查询下标=1
        while 查询下标<len(查询):
            本行=[无匹配]*len(名称)
            左=无匹配
            再左=无匹配
            最佳空隙=无匹配
            格=0
            while 格<len(名称):
                先前=上一[格]
                if 再左!=无匹配:
                    最佳空隙=max(最佳空隙,再左+格-2)
                if 名称[格]==查询[查询下标]:
                    加=1+类.边界加分(名称,格)
                    分=无匹配
                    if 左!=无匹配:
                        分=左+加+4
                    if 最佳空隙!=无匹配:
                        分=max(分,最佳空隙+加+1-格)
                    本行[格]=分
                再左=左
                左=先前
                格+=1
            上一=本行
            查询下标+=1
        最佳=无匹配
        for 分 in 上一:
            最佳=max(最佳,分)
        if 最佳==无匹配:
            return None
        return 最佳

    @classmethod
    def 按名排序(类,项表:list,原始查询:str)->list:
        '按菜单查询对命名项排序。项为含 name、可选 label 的 dict。空查询返回原列表'
        查询=原始查询.lower()
        #空查询保持调用方给的顺序
        if 查询=='':
            return 项表
        入选=[]
        下标=0
        #名称和标签里取较强的那一档
        for 项 in 项表:
            键表=[项['name']]
            标签=项.get('label')
            if 标签 is not None:
                键表.append(标签)
            前缀=False
            分=None
            for 键 in 键表:
                小写=键.lower()
                键分=类.对齐分(小写,查询)
                if 键分 is None:
                    continue
                if 小写.startswith(查询):
                    前缀=True
                if 分 is None:
                    分=键分
                else:
                    分=max(分,键分)
            if 分 is not None:
                入选.append(类(原项=项,源序=下标,前缀=前缀,分数=分))
            下标+=1

        def 排序键(匹配:名次匹配)->tuple:
            '前缀优先，再分，再源序'
            前=1 if 匹配.前缀 else 0
            return (-前,-匹配.分数,匹配.源序)
        入选.sort(key=排序键)
        return [匹配.原项 for 匹配 in 入选]


class 菜单项(button):
    '菜单里一条可点项。危险与选中只是额外类名，字符串图标走材料图标'
    def __init__(自身,条目:菜单条目,点击回调:可调用):
        '条目是菜单条目数据类。标签为空串时留一个空格，图标为空时只放文字'
        类列=['菜单项']
        if 条目.危险:
            类列.append('菜单危险')
        if 条目.选中:
            类列.append('菜单选中')
        属性={
            'type':'button',
            'class':类列,
            'data-dsh-css':样式模块,
            '被点击时':点击回调,
        }
        if 条目.禁用:
            属性['disabled']=True
        文=条目.标签 if 条目.标签!='' else ' '
        #字符串要包一层 span 才能当子节点；元素描述与页面节点原样放
        if type(文) is str:
            文节点=span({},文)
        else:
            文节点=文
        图标=条目.图标
        if 图标 is None or 图标=='':
            super().__init__(属性,文节点)
            return
        if type(图标) is str:
            图标节点=材料图标(图标)
        else:
            图标节点=图标
        super().__init__(属性,图标节点,文节点)


class 菜单(组件):
    '锚与打开时的菜单列。open 只看业主给的份额，列由渲染器安放在自己的坑里'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '记下份额。子菜单开合留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.开子标识=None

    def 子组件(自身)->tuple:
        '打开时声明菜单列。列留在菜单根里，位置由样式表相对根算'
        规格=菜单规格.从份额(自身.属性)
        if 规格.打开 is not True:
            return ()
        return (('列',菜单表面,{
            '子':自身.列内容(规格),
            '对齐':规格.对齐,
            '侧':规格.锚点侧,
            '紧凑':规格.紧凑,
            '附加类':'菜单列',
            '角色':规格.角色,
        }),)

    def 渲染(自身)->元素:
        '锚箱，打开时把渲染器安放好的列嵌进同一棵树'
        规格=菜单规格.从份额(自身.属性)
        类列=['菜单',规格.对齐,规格.锚点侧]
        if 规格.附加类 is not None:
            类列.append(规格.附加类)
        块=[]
        锚=规格.锚节点
        if type(锚) in (list,tuple):
            for 片 in 锚:
                if 片 != None:
                    块.append(片)
        elif 锚 != None:
            块.append(锚)
        列=自身.取坑('列')
        if 列 != None:
            块.append(列)
        return span({
            'class':类列,
            'data-dsh-css':样式模块,
            'data-anchor-side':规格.锚点侧,
            'data-anchor-align':规格.对齐,
            '指针离开时':自身.指针离开,
        },*块)

    def 画一条(自身,规格:菜单规格,条目:菜单条目)->list:
        '分隔、标题或可点项。子菜单开着就接在该项后面'
        if 条目.种类=='分隔':
            return [div({'class':'菜单隔','data-dsh-css':样式模块})]
        if 条目.种类=='标题':
            return [div({'class':'菜单标','data-dsh-css':样式模块},条目.标签)]

        def 点击_菜单项(_事件:JavaScript对象|None=None,标识:object=条目.标识,子菜单:tuple|None=条目.子菜单):
            '有子菜单就记下并换自己。普通项把选择和关闭交给业主'
            if 子菜单 is not None:
                自身.开子标识=标识
                自身.刷新()
                return
            选择=规格.回调.选择
            if 选择 is not None:
                选择(标识)
            关闭=规格.回调.关闭
            if 关闭 is not None:
                关闭()
        片=[菜单项(条目,点击_菜单项)]
        if 条目.子菜单 is None or 自身.开子标识!=条目.标识:
            return 片
        内=[]
        for 子 in 条目.子菜单:
            for 块 in 自身.画一条(规格,子):
                内.append(块)
        片.append(div({'class':'子菜单','data-dsh-css':样式模块},*内))
        return 片

    def 列内容(自身,规格:菜单规格)->tuple:
        '条目在前，有脚时再包一层'
        块=[]
        for 条目 in 规格.条目列:
            for 片 in 自身.画一条(规格,条目):
                块.append(片)
        if len(规格.脚条目列)==0:
            return tuple(块)
        脚=[]
        for 条目 in 规格.脚条目列:
            for 片 in 自身.画一条(规格,条目):
                脚.append(片)
        块.append(div({'class':'菜单脚','data-dsh-css':样式模块},*脚))
        return tuple(块)

    def 指针离开(自身,_事件:JavaScript对象|None=None):
        '只有份额要求离开即关、并且当前开着才通知'
        规格=菜单规格.从份额(自身.属性)
        if 规格.离开关闭 is not True or 规格.打开 is not True:
            return
        关闭=规格.回调.关闭
        if 关闭 is not None:
            关闭()


@数据类
class 粘性组:
    '一个菜单分组在观察器里的状态。字段随观察记录就地更新'
    分组元素:object
    标题:object
    起点:object
    顶上:bool=False
    越过:bool=False
    粘住:bool=False
    顶上时刻:float=float('-inf')
    越过时刻:float=float('-inf')


class 粘性观察器:
    '一列菜单的粘性组观察：滚过起点后吸顶，尺寸变化后重算'
    @staticmethod
    def 空拆()->可调用:
        '没有观察器或没有分组时，拆除是空操作'
        return lambda: None

    @classmethod
    def 观察(类,视口:JavaScript对象)->可调用:
        '标题在越过视口顶时标 data-stuck。没有观察器就保持透明。返回拆除函数'
        窗口=视口.ownerDocument.defaultView
        if 窗口.IntersectionObserver == None or 窗口.ResizeObserver == None:
            return 类.空拆
        组列=[]
        for 节 in 视口.查询全部元素(':scope > [data-menu-group]'):
            标题=节.查询元素(':scope > [data-menu-group-heading]')
            起点=节.查询元素(':scope > [data-menu-group-start]')
            if 标题 is None or 起点 is None:
                continue
            组列.append(粘性组(分组元素=节,标题=标题,起点=起点))
        if len(组列)==0:
            return 类.空拆
        已拆=False
        条观察=None
        视口高=None
        按节={}
        按起点={}
        for 项 in 组列:
            按节[项.分组元素]=项
            按起点[项.起点]=项
        #哨兵看越过，视口变高时重挂顶边

        def 画出(项:粘性组):
            '顶上且已越过才粘住'
            粘=项.顶上 and 项.越过
            if 项.粘住==粘:
                return
            项.粘住=粘
            if 粘:
                项.标题.setAttribute('data-stuck','')
            else:
                项.标题.removeAttribute('data-stuck')

        def 起点回调(记录:JavaScript对象,观察者:JavaScript对象|None=None):
            '哨兵相对视口顶的位置'
            if 已拆:
                return
            序=0
            长度=len(记录)
            while 序<长度:
                条=记录[序]
                序+=1
                项=按起点.get(条.target)
                if 项 is None or 条.rootBounds is None or 条.time<项.越过时刻:
                    continue
                项.越过=条.boundingClientRect.top<条.rootBounds.top
                项.越过时刻=条.time
                画出(项)

        起点观察=页面样式工具.开交叉观察(窗口,起点回调,{'root':视口,'threshold':[0,1]})
        for 项 in 组列:
            起点观察.observe(项.起点)

        def 尺寸回调(记录:JavaScript对象,观察者:JavaScript对象|None=None):
            '视口高度变了就重挂一条顶边观察'
            nonlocal 条观察,视口高
            if 已拆:
                return
            序=0
            长度=len(记录)
            while 序<长度:
                条=记录[序]
                序+=1
                if 条.target is not 视口:
                    continue
                if 条.contentRect.height==视口高:
                    continue
                视口高=条.contentRect.height
                if 条观察 is not None:
                    条观察.disconnect()

                def 条回调(相交:JavaScript对象):
                    '截面过顶边时更新粘住'
                    if 已拆:
                        return
                    序=0
                    长度=len(相交)
                    while 序<长度:
                        交=相交[序]
                        序+=1
                        项=按节.get(交.target)
                        if 项 is None or 交.rootBounds is None:
                            continue
                        顶=交.rootBounds.top
                        if 交.time>=项.顶上时刻:
                            项.顶上=交.isIntersecting is True and 交.boundingClientRect.bottom>顶
                            项.顶上时刻=交.time
                        if 交.time>=项.越过时刻:
                            项.越过=交.boundingClientRect.top<顶
                            项.越过时刻=交.time
                        画出(项)

                边距='0px 0px '+str(min(1,视口高)-视口高)+'px 0px'

                def 真正(相交:JavaScript对象,观察者:JavaScript对象|None=None):
                    '过期的观察器不再改标题'
                    if 已拆 or 条观察 is not 观察者:
                        return
                    条回调(相交)
                这一份=页面样式工具.开交叉观察(窗口,真正,{
                    'root':视口,
                    'rootMargin':边距,
                    'threshold':0,
                })
                条观察=这一份
                for 项 in 组列:
                    这一份.observe(项.分组元素)
        尺寸观察=页面样式工具.开尺寸观察(窗口,尺寸回调)
        尺寸观察.observe(视口)

        def 拆除():
            '卸掉观察并清掉 data-stuck'
            nonlocal 已拆
            if 已拆:
                return
            已拆=True
            起点观察.disconnect()
            if 条观察 is not None:
                条观察.disconnect()
            尺寸观察.disconnect()
            for 项 in 组列:
                项.标题.removeAttribute('data-stuck')
        return 拆除
