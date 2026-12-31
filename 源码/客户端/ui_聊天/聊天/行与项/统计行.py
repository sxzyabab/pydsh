from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,dd,div,dl,dt,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 锚名工具,摆位规格
lazy from ..卡片.令牌格式 import 令牌格式
lazy from ..样式_统计行 import 样式模块,所有样式 as 统计行样式
lazy from ..样式_统计对话框 import 样式模块 as 对话框模块,所有样式 as 统计对话框样式
lazy from .统计计算 import 会话统计工具

__all__=[
    '会话统计工具',
    '活动胶囊','用量胶囊','所有样式',
]

所有样式=[*统计行样式,*统计对话框样式]#胶囊与对话框两张表


@数据类(frozen=True)
class 胶囊规格:
    '''一颗统计胶囊的只读形状。
    标签是要塞进胶囊的子节点元组，无障碍 是按钮名；
    对话为 False 时只画静态胶囊，标题、标题值、题图与行表都不用；
    题图是图标描述，缺席时为 None。
    '''
    标签:tuple=()
    无障碍:str=''
    对话:bool=False
    标题:str=''
    标题值:object=None
    题图:object=None
    行表:tuple=()


class 读数标签(span):
    '胶囊里过长会省略的读数'
    def __init__(自身,*子节点:object):
        super().__init__({'class':'label','data-dsh-css':样式模块},*子节点)


class 紧凑读数(span):
    '不打开对话框时的紧凑读数'
    def __init__(自身,*子节点:object):
        super().__init__({'class':'pill','data-dsh-css':样式模块},*子节点)


class 胶囊标签:
    '胶囊标签的拼装'
    @staticmethod
    def 拼标签(第一:object,第二:object)->object:
        '两项之间放一个不进无障碍名的间隔点'
        子=[第一]
        if 第二 is not None:
            子.append(span({
                'class':'sep',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            },text('·')))
            子.append(第二)
        return span({},*子)


class 统计胶囊(组件):
    '统计胶囊的共用壳：锚、展开时贴在锚上方、再点一次收起'
    __样式表__=所有样式
    种类=''

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开关留到实例上。锚名一次定下，跨轮不变'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.锚名=锚名工具.新锚名('stats')

    def 读读数(自身)->胶囊规格|None:
        '子类把这一轮的读数归一成 胶囊规格。没有可显示的读数时返回 None'
        raise NotImplementedError(type(自身).__name__+' 没有实现 读读数')

    def 渲染(自身)->object:
        '静态胶囊，或可点开的按钮与贴在它上方的面板'
        读数=自身.读读数()
        属性={
            'class':'anchor',
            'data-dsh-css':样式模块,
            'data-composer-stat':自身.种类,
        }
        if 读数 is None:
            return span({**属性,'hidden':True})
        头子=[]
        if 读数.题图 is not None:
            头子.append(读数.题图)
        头子.extend(读数.标签)
        标=读数标签(*头子)
        if not 读数.对话:
            return span(属性,紧凑读数(标))
        属性['style']='anchor-name:'+自身.锚名
        钮=button({
            'type':'button',
            'class':'pill',
            'data-dsh-css':样式模块,
            'aria-haspopup':'dialog',
            'aria-expanded':'true' if 自身.打开 else 'false',
            'aria-label':读数.无障碍,
            '被点击时':自身.切换,
        },标)
        if not 自身.打开:
            return span(属性,钮)
        return span(属性,钮,自身.计算面板(读数))

    def 计算面板(自身,读数:胶囊规格)->object:
        '标题、分隔线与读数表。位置由 CSS 锚点算，不量尺寸'
        #题图可缺，标题值另起一格
        题子=[]
        if 读数.题图 is not None:
            题子.append(读数.题图)
        题子.append(text(读数.标题))
        标子=[span({'class':'titleLabel','data-dsh-css':对话框模块},*题子)]
        if 读数.标题值 is not None:
            标子.append(span({'class':'titleValue','data-dsh-css':对话框模块},
                text(读数.标题值)))
        表属性={'class':'details','data-dsh-css':对话框模块}

        #活动与用量的表标记不同
        if 自身.种类=='activity':
            表属性['data-session-stats-details']=''
        else:
            表属性['data-session-stats-usage']=''
        表子=[]
        for 名,值 in 读数.行表:
            表子.append(dt({},text(名)))
            表子.append(dd({},text(值)))
        return div({
            'class':'panel',
            'data-dsh-css':对话框模块,
            'role':'dialog',
            'aria-label':读数.标题,
        },
            div({'class':'title','data-dsh-css':对话框模块},*标子),
            div({
                'class':'titleRule',
                'data-dsh-css':对话框模块,
                'aria-hidden':'true',
            }),
            dl(表属性,*表子),样式=摆位规格(
                锚点侧='top',对齐='center').定位样式(自身.锚名))

    def 切换(自身,事件:object=None):
        '开关这一份对话框'
        自身.打开=not 自身.打开
        自身.刷新()


class 活动胶囊(统计胶囊):
    '轮次、步数和整段会话的输出速度。简洁档只留速度'
    种类='activity'

    def 读读数(自身)->胶囊规格|None:
        '没有计时行时保持静态胶囊，不打开空对话框'
        #先取档位和会话统计，没解码时间就没有速度
        属性=自身.属性
        用量源=属性['性能用量'] if '性能用量' in 属性 else None
        模式=用量源.读快照() if 用量源 is not None else 'detailed'
        聊天目标=属性['聊天目标'] if '聊天目标' in 属性 else None
        投影=属性['投影'] if '投影' in 属性 else None
        统计=会话统计工具.会话统计(聊天目标,投影)
        解码毫秒=统计['decodeMs'] if 'decodeMs' in 统计 else 0
        解码毫秒=解码毫秒 if 解码毫秒 is not None else 0
        速度=会话统计工具.解码速度(统计) if 解码毫秒>0 else None
        轮=统计['turns'] if 'turns' in 统计 else 0
        步=统计['steps'] if 'steps' in 统计 else 0
        轮=轮 if 轮 is not None else 0
        步=步 if 步 is not None else 0

        #简洁档只回速度
        if 模式=='compact':
            if 速度 is None:
                return None
            return 胶囊规格(
                标签=(text(速度),),
                无障碍=速度,
                题图=具名图标.增强16({}),
            )
        if 步==0:
            return None
        计数=f'{轮} 轮 {步} 步'
        标签=(胶囊标签.拼标签(text(计数),text(速度) if 速度 is not None else None),)
        无障碍=计数 if 速度 is None else 计数+' · '+速度
        模型毫秒=统计['llmMs'] if 'llmMs' in 统计 else 0
        工具毫秒=统计['toolMs'] if 'toolMs' in 统计 else 0
        首步=统计['ttftSteps'] if 'ttftSteps' in 统计 else 0
        模型毫秒=模型毫秒 if 模型毫秒 is not None else 0
        工具毫秒=工具毫秒 if 工具毫秒 is not None else 0
        首步=首步 if 首步 is not None else 0
        无行=模型毫秒<=0 and 工具毫秒<=0 and 首步<=0 and 速度 is None
        if 无行:
            return 胶囊规格(标签=标签,无障碍=无障碍,题图=具名图标.增强16({}))

        #对话框只收大于零的计时
        行=[]
        if 模型毫秒>0:
            行.append(('模型用时',会话统计工具.格式化时长(模型毫秒)))
        if 工具毫秒>0:
            行.append(('工具调用用时',会话统计工具.格式化时长(工具毫秒)))
        if 首步>0:
            首时=统计['ttftMs'] if 'ttftMs' in 统计 else 0
            首时=首时 if 首时 is not None else 0
            行.append(('首 token 平均（TTFT）',会话统计工具.格式化时长(首时/首步)))
        if 速度 is not None:
            行.append(('输出速度（TPS）',速度))
        return 胶囊规格(
            标签=标签,
            无障碍=无障碍,
            对话=True,
            标题='会话统计',
            题图=具名图标.增强16({}),
            行表=tuple(行),
        )


class 用量胶囊(统计胶囊):
    '整份日志的令牌总量和缓存命中。简洁档只留命中率'
    种类='usage'

    def 读读数(自身)->胶囊规格|None:
        '输入和输出都是 0 时不显示'
        #投影没有用量面就不显示
        属性=自身.属性
        用量源=属性['性能用量'] if '性能用量' in 属性 else None
        模式=用量源.读快照() if 用量源 is not None else 'detailed'
        投影=属性['投影'] if '投影' in 属性 else None
        用量=投影.面('tokenUsage').取快照() if 投影 is not None else None
        if type(用量) is not dict:
            return None
        输入=会话统计工具.计费输入令牌(用量)
        输出=用量['outputTokens'] if 'outputTokens' in 用量 else 0
        输出=输出 if 输出 is not None else 0
        if 输入==0 and 输出==0:
            return None
        命中=会话统计工具.缓存命中百分(用量)
        命中文=None if 命中 is None else f'缓存命中 {命中}%'

        #简洁档只留命中率
        if 模式=='compact':
            if 命中文 is None:
                return None
            return 胶囊规格(
                标签=(text(命中文),),
                无障碍=命中文,
                题图=具名图标.数据16({}),
            )
        总计=输入+输出
        总数=f'{令牌格式.格式化令牌(总计)} tok'
        标签=(胶囊标签.拼标签(text(总数),text(命中文) if 命中文 is not None else None),)
        无障碍=总数 if 命中文 is None else 总数+' · '+命中文

        #缓存写入为零不单列
        行=[]
        if 命中 is not None:
            行.append(('缓存命中',命中+'%'))
        行.append(('未缓存输入',会话统计工具.精确计数(用量['uncachedInputTokens'])))
        行.append(('缓存读取',会话统计工具.精确计数(用量['cacheReadTokens'])))
        写入=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else 0
        if 写入!=0:
            行.append(('缓存写入',会话统计工具.精确计数(写入)))
        行.append(('输出',会话统计工具.精确计数(用量['outputTokens'])))
        return 胶囊规格(
            标签=标签,
            无障碍=无障碍,
            对话=True,
            标题='Token 用量',
            标题值=会话统计工具.精确计数(总计),
            题图=具名图标.数据16({}),
            行表=tuple(行),
        )
