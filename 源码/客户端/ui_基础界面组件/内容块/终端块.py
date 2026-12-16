'终端块与差异块：等宽输出卡片，渲染只算一棵描述'
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用
from ....基础设施.通用工具 import 路径转正斜杠
from ..组件 import 组件
from ..品牌与图标.图标与画稿 import 材料图标
from .ansi import 头尾封顶,解析ansi行
from ...样式工具 import 写剪贴板
from ....工具.线程调度 import 排期#复制反馈的定时走进程内定时堆
from ..原语控件.按钮 import 命令文字,命令文本所有样式 as 命令文本样式表
from ..原语控件.状态与动效 import 状态点标记
from ..原语控件.按钮 import 胶囊标记,胶囊所有样式 as 胶囊样式表
from ..样式_终端块 import 样式模块,所有样式 as 终端块样式表
from ..样式_差异块 import 样式模块 as 差异块样式模块,所有样式 as 差异块样式表
from pywebbridge.元素 import button,div,span

__all__=[
    '终端块','差异块','差异行',
    '默认终端最大行','默认差异最大行',
    '默认标签','计算提示标签','计算状态文字','计算运行态',
    '所有样式',
]

默认终端最大行=16
复制反馈毫秒=1000
未传=object()#退出码与信号的缺席占位，区别于显式 None
默认差异最大行=16
所有样式=差异块样式表


def 计算提示标签(工作目录,家目录):
    '家目录收成 ~，其余取末段，末段为空时退回原路径'
    目录文本=工作目录.rstrip('/\\')
    家目录文本=家目录.rstrip('/\\') if 家目录 is not None else None
    if 家目录文本 is not None and 目录文本==家目录文本:
        return '~'
    分段=路径转正斜杠(目录文本).split('/')
    末段=分段[-1] if len(分段)>0 else ''
    if 末段=='':
        return 工作目录
    return 末段


def 计算信号标签(信号):
    '信号胶囊的文字'
    return '信号 '+str(信号)


def 计算退出码标签(退出码):
    '退出码胶囊的文字'
    return '退出码 '+str(退出码)


def 计算展开其余无障碍(隐藏行数):
    '展开其余 N 行的无障碍名'
    return '展开其余 '+str(隐藏行数)+' 行输出'


def 计算展开其余标(隐藏行数):
    '展开其余 N 行的可见文字'
    return '… 其余 '+str(隐藏行数)+' 行'


def 计算命令行标签(行号):
    '命令行的无障碍名，从 1 计'
    return '第 '+str(行号)+' 行命令'


@数据类(frozen=True)
class 终端标签:
    '终端块用到的全部文案'
    信号:可调用
    退出码:可调用
    无退出码:str
    运行中:str
    失败:str
    已完成:str
    复制:str
    已复制:str
    无输出:str
    收起无障碍:str
    收起:str
    展开无障碍:object
    展开:object
    命令行:可调用


默认标签=终端标签(
    信号=计算信号标签,
    退出码=计算退出码标签,
    无退出码='无退出码',
    运行中='运行中',
    失败='失败',
    已完成='已完成',
    复制='复制',
    已复制='复制成功',
    无输出='无输出',
    收起无障碍='收起输出',
    收起='收起',
    展开无障碍=计算展开其余无障碍,
    展开=计算展开其余标,
    命令行=计算命令行标签,
)


@数据类(frozen=True)
class 终端段:
    '一段带样式的输出，样式是外部协议里的 CSS 映射'
    文本:str=''
    样式:dict|None=None


@数据类(frozen=True)
class 终端行:
    '一行输出，由若干段组成'
    段列:tuple=()


@数据类(frozen=True)
class 终端状态:
    '运行态与读屏文字'
    状态:str
    标签:str


def 解析输出行(输出):
    'ansi 输出归一成终端行元组，尾换行只是终止符不画空行'
    原始行列表=解析ansi行(输出)
    if len(原始行列表)>1:
        末行=原始行列表[-1]
        全空=True
        for 片段 in 末行:
            文本=片段.get('text')
            文本='' if 文本 is None else 文本
            if 文本!='':
                全空=False
                break
        if 全空:
            原始行列表=原始行列表[:-1]
    行列表=[]
    for 原始行 in 原始行列表:
        片段列=[]
        for 片段 in 原始行:
            文本=片段.get('text')
            文本='' if 文本 is None else 文本
            样式=片段.get('style')
            if 样式 is not None and type(样式) is not dict:
                raise TypeError('终端输出段的 style 必须是 dict')
            片段列.append(终端段(文本=str(文本),样式=样式))
        行列表.append(终端行(段列=tuple(片段列)))
    return tuple(行列表)


def 解析终端标签(属性):
    '标签在构造时归一一次，labels 必须是 dict'
    覆写=属性.get('labels')
    覆写={} if 覆写 is None else 覆写
    if type(覆写) is not dict:
        raise TypeError('终端块的 labels 必须是 dict')
    return 终端标签(
        信号=覆写.get('signal',默认标签.信号),
        退出码=覆写.get('exitCode',默认标签.退出码),
        无退出码=覆写.get('noExitCode',默认标签.无退出码),
        运行中=覆写.get('running',默认标签.运行中),
        失败=覆写.get('failed',默认标签.失败),
        已完成=覆写.get('done',默认标签.已完成),
        复制=覆写.get('copy',默认标签.复制),
        已复制=覆写.get('copied',默认标签.已复制),
        无输出=覆写.get('noOutput',默认标签.无输出),
        收起无障碍=覆写.get('collapseAria',默认标签.收起无障碍),
        收起=覆写.get('collapse',默认标签.收起),
        展开无障碍=覆写.get('expandAria',默认标签.展开无障碍),
        展开=覆写.get('expand',默认标签.展开),
        命令行=覆写.get('commandLine',默认标签.命令行),
    )


def 读取标签文字(标签项,隐藏行数):
    '标签项可能是固定字符串，也可能是按隐藏行数取文的函数'
    if type(标签项) is str:
        return 标签项
    return 标签项(隐藏行数)


def 计算状态文字(退出码,信号,标签):
    '信号优先。None 表示没有退出码，缺省且无信号是干净退出，给 None'
    if 信号 is not 未传:
        return 标签.信号(信号)
    if 退出码 is None:
        return 标签.无退出码
    if 退出码 is not 未传 and 退出码!=0:
        return 标签.退出码(退出码)
    return None


def 计算运行态(运行中,退出码,信号,标签):
    '运行中、失败或已完成'
    if 运行中:
        return 终端状态(状态='ongoing',标签=标签.运行中)
    if 计算状态文字(退出码,信号,标签) is not None:
        return 终端状态(状态='error',标签=标签.失败)
    return 终端状态(状态='done',标签=标签.已完成)


@数据类(frozen=True)
class 终端视图:
    '一轮终端块的全部只读结果'
    标签:终端标签
    行列表:tuple
    命令行:tuple
    工作目录:object
    家目录:object
    运行中:object
    有主体:bool
    无内容:bool
    运行状态:终端状态
    状态胶囊:object
    显示状态:bool
    最大行:int
    复制原文:str
    可复制:bool


class 输出片段(span):
    '一段输出。有样式就随建树一次写进 style'
    def __init__(自身,片段):
        节点属性={'data-dsh-css':样式模块}
        if 片段.样式 is None:
            super().__init__(节点属性,片段.文本)
            return
        样式={}
        for 键名,值 in 片段.样式.items():
            样式[键名]=值 if type(值) is str else str(值)
        super().__init__(节点属性,片段.文本,样式=样式)


class 输出行节点(div):
    '一行输出，无段时也给一个空 span'
    def __init__(自身,输出行):
        if len(输出行.段列)==0:
            super().__init__({'class':'line','data-dsh-css':样式模块},span({},''))
            return
        super().__init__({'class':'line','data-dsh-css':样式模块},
            *[输出片段(片段) for 片段 in 输出行.段列])


class 命令行区(div):
    '命令行的每一行：状态点只第一行带，目录只第一行带 cwd'
    def __init__(自身,视图):
        行描述列=[]
        序号=0
        while 序号<len(视图.命令行):
            行子=[]
            if 序号==0 and 视图.显示状态:
                行子.append(状态点标记(
                    状态=视图.运行状态.状态,
                    附加类='runState',
                    额外属性={'data-dsh-css':样式模块},
                ))
            if 序号>0 or 视图.工作目录 is None:
                目录文='$'
            else:
                目录文=计算提示标签(视图.工作目录,视图.家目录)
            行子.append(span({'class':'cwd','data-dsh-css':样式模块},目录文))
            命令节点=命令文字(视图.命令行[序号],视图.标签.命令行(序号+1),附加类='command')
            命令节点.属性['data-dsh-css']=样式模块#终端的选择器挂在 .block 之下
            行子.append(命令节点)
            行描述列.append(div({
                'class':'promptLine',
                'data-dsh-css':样式模块,
            },*行子))
            序号=序号+1
        super().__init__({},*行描述列)


class 终端头部(div):
    '提示行、状态胶囊与复制钮'
    def __init__(自身,视图,已复制,点击复制):
        提示子=[]
        if 视图.显示状态:
            提示子.append(span({
                'class':'runStateLabel',
                'data-dsh-css':样式模块,
            },视图.运行状态.标签))
        提示子.append(命令行区(视图))
        头子=[div({'class':'prompt','data-dsh-css':样式模块},*提示子)]
        if 视图.状态胶囊 is not None:
            头子.append(胶囊标记(
                视图.状态胶囊,
                附加类='status',
                额外属性={'data-dsh-css':样式模块},
            ))
        if 视图.可复制:
            头子.append(button({
                'type':'button',
                'class':'copyButton',
                'data-dsh-css':样式模块,
                '被点击时':点击复制,
            },视图.标签.已复制 if 已复制 else 视图.标签.复制))
        super().__init__({'class':'header','data-dsh-css':样式模块},*头子)


class 输出主体(div):
    '空输出一句；否则头尾封顶的输出与展开钮'
    def __init__(自身,视图,已展开,点击展开):
        if 视图.无内容:
            super().__init__({'class':'empty','data-dsh-css':样式模块},视图.标签.无输出)
            return
        度量=头尾封顶(len(视图.行列表),视图.最大行,已展开)
        头行=视图.行列表[:度量.头行] if 度量.已封顶 else 视图.行列表
        尾行=视图.行列表[len(视图.行列表)-度量.尾行:] if 度量.已封顶 else []
        输出子=[div({},*[输出行节点(输出行) for 输出行 in 头行])]
        if 度量.隐藏>0:
            if 已展开:
                展开名=视图.标签.收起无障碍
                展开文=视图.标签.收起
            else:
                展开名=读取标签文字(视图.标签.展开无障碍,度量.隐藏)
                展开文=读取标签文字(视图.标签.展开,度量.隐藏)
            输出子.append(button({
                'type':'button',
                'class':'expand',
                'data-dsh-css':样式模块,
                'aria-expanded':'true' if 已展开 else 'false',
                'aria-label':str(展开名),
                '被点击时':点击展开,
            },str(展开文)))
        输出子.append(div({},*[输出行节点(输出行) for 输出行 in 尾行]))
        super().__init__({'class':'output','data-dsh-css':样式模块},*输出子)


class 终端块(组件):
    '终端卡：命令行、输出、退出状态、复制与展开'
    __样式表__=(*终端块样式表,*胶囊样式表,*命令文本样式表)
    必需份额=('command',)

    def __init__(自身,属性):
        '只记份额；展开、复制反馈与定时取消器留到这一轮'
        super().__init__(属性)
        自身.已展开=False
        自身.已复制=False
        自身.取消复制反馈=None

    def 渲染(自身):
        '头与主体，根标记运行态与有没有主体'
        视图=自身.计算终端视图()
        子节点列=[终端头部(视图,自身.已复制,自身.点击_复制按钮)]
        if 视图.有主体:
            子节点列.append(输出主体(视图,自身.已展开,自身.点击_展开按钮))
        类名='block'
        附加类=自身.属性.get('class')
        if type(附加类) is str and 附加类!='':
            类名=类名+' '+附加类
        return div({
            'class':类名,'data-dsh-css':样式模块,'data-terminal':'',
            'data-running':'' if 视图.运行中 else None,
            'data-body':'' if 视图.有主体 else None,
        },*子节点列)

    def 计算终端视图(自身):
        '把这一轮的份额算成一份只读视图'
        标签=解析终端标签(自身.属性)
        输出=自身.属性.get('output')
        输出='' if 输出 is None else 输出
        行列表=解析输出行(输出)
        运行中=自身.属性.get('running')
        后台=自身.属性.get('background')
        #先看输出里有没有可见文字
        #先看输出里有没有可见文字
        无内容=True#全空输出不画输出区，运行中的空输出只留提示行
        for 输出行 in 行列表:
            for 片段 in 输出行.段列:
                if 片段.文本.strip()!='':
                    无内容=False
                    break
            if 无内容 is False:
                break
        #再收命令行、复制原文和状态点
        退出码=自身.属性.get('exitCode',未传)
        信号=自身.属性.get('signal',未传)
        最大行=自身.属性.get('maxLines')
        if 最大行 is None:
            最大行=默认终端最大行
        命令=自身.属性['command']
        命令体=命令[:-1] if type(命令) is str and 命令.endswith('\n') else 命令
        if 命令体 is None or 命令体=='':
            命令行=('',)
        else:
            命令行=tuple(str(命令体).split('\n'))#尾换行是终止符，不是空的一行
        复制原文=自身.属性.get('copyText')
        if 复制原文 is None:
            复制原文=输出
        可复制=自身.属性.get('copyText') is not None
        画状态点=自身.属性.get('runStateDot') is not False
        前台已结束=后台 is False and 运行中 is False
        if 可复制 is False and 前台已结束 and 无内容 is False:
            可复制=True
        return 终端视图(
            标签=标签,
            行列表=行列表,
            命令行=命令行,
            工作目录=自身.属性.get('cwd'),
            家目录=自身.属性.get('home'),
            运行中=运行中,
            有主体=后台 is False and (运行中 is False or 无内容 is False),
            无内容=无内容,
            运行状态=计算运行态(运行中,退出码,信号,标签),
            状态胶囊=None if 后台 else 计算状态文字(退出码,信号,标签),
            显示状态=画状态点 and (后台 is False or 运行中),
            最大行=最大行,
            复制原文=复制原文,
            可复制=可复制,
        )

    def 点击_展开按钮(自身,_事件=None):
        '翻转封顶'
        自身.已展开=not 自身.已展开
        自身.刷新()

    def 点击_复制按钮(自身,_事件=None):
        '写入剪贴板，成功后才起一秒的已复制反馈'
        视图=自身.计算终端视图()
        if not 视图.可复制 or not 写剪贴板(视图.复制原文):
            return
        自身.已复制=True
        if 自身.取消复制反馈 is not None:
            自身.取消复制反馈()
        自身.取消复制反馈=排期(复制反馈毫秒,自身.确认复制反馈到时)
        自身.刷新()

    def 确认复制反馈到时(自身):
        '一秒后改回复制'
        自身.已复制=False
        自身.取消复制反馈=None
        自身.刷新()

    def 拆除(自身):
        '先停掉复制反馈的定时，再放掉根与坑'
        if 自身.取消复制反馈 is not None:
            自身.取消复制反馈()
            自身.取消复制反馈=None
        super().拆除()


@数据类(frozen=True)
class 差异行:
    '差异卡片里的一行。种类是 path、gap、del、add 之一'
    种类:str
    行文:str


class 差异块(组件):
    '差异行卡片：增删行着色、复制与展开'
    __样式表__=所有样式
    必需份额=('diffs',)

    def __init__(自身,属性):
        '只记份额；展开留到这一轮'
        super().__init__(属性)
        自身.已展开=False

    def 渲染(自身):
        '路径头、增删行、页脚与复制钮。没有差异行时只交出空根'
        行列表,增行数,删行数,文件数=自身.排列差异行(自身.属性['diffs'])
        类名='差异块'
        附加类=自身.属性.get('class')
        if type(附加类) is str and 附加类!='':
            类名=类名+' '+附加类
        if len(行列表)==0:
            return div({'class':类名,'data-dsh-css':差异块样式模块})
        #封顶后的可见行再铺成带前缀的行
        度量=自身.计算封顶度量(len(行列表))
        if 度量.已封顶:
            可见行=行列表[:度量.头行]+行列表[len(行列表)-度量.尾行:]
        else:
            可见行=行列表
        行描述列=[]
        for 差异行项 in 可见行:
            行描述列.append(div({
                'class':自身.计算差异行类名(差异行项.种类),
                'data-dsh-css':差异块样式模块,
            },自身.计算差异行前缀(差异行项.种类)+差异行项.行文))
        return div({'class':类名,'data-dsh-css':差异块样式模块},
            div({'class':'差异行箱','data-dsh-css':差异块样式模块},*行描述列),
            button({
                'type':'button',
                'data-dsh-css':差异块样式模块,
                '被点击时':自身.点击_切换按钮,
            },'└ +'+str(增行数)+' -'+str(删行数)+' · '+str(文件数)+' 个文件'),
            button({
                'type':'button',
                'data-dsh-css':差异块样式模块,
                'aria-label':'复制',
                '被点击时':自身.点击_复制按钮,
            },材料图标('content_copy')),
        )

    def 计算封顶度量(自身,行数):
        '这一轮的头尾封顶度量'
        最大行=自身.属性.get('maxLines',默认差异最大行)
        return 头尾封顶(行数,最大行,自身.已展开)

    def 点击_切换按钮(自身,_事件=None):
        '封顶时展开或收起，没封顶按钮不做事'
        行列表,_,_,_=自身.排列差异行(自身.属性['diffs'])
        if 自身.计算封顶度量(len(行列表)).隐藏<=0:
            return
        自身.已展开=not 自身.已展开
        自身.刷新()

    def 点击_复制按钮(自身,_事件=None):
        '带 -/+ 前缀的整段差异写进剪贴板'
        行列表,_,_,_=自身.排列差异行(自身.属性['diffs'])
        写剪贴板(自身.计算复制文本(行列表))

    def 拆分内容行(自身,文本):
        '空串零行，尾换行是终止符不是空行'
        if 文本=='':
            return []
        正文=文本[:-1] if 文本.endswith('\n') else 文本
        return 正文.split('\n')

    def 排列差异行(自身,差异列表):
        '路径头开新文件，同文件第二 hunk 用 ⋯ 缝。差异是外部协议 dict'
        行列表=[]
        路径集=set()
        增行数=0
        删行数=0
        前路径=None
        for 条目 in 差异列表:
            路径=条目.get('path')
            路径='' if 路径 is None else 路径
            路径集.add(路径)
            if 路径!=前路径:
                行列表.append(差异行(种类='path',行文=路径))
            else:
                行列表.append(差异行(种类='gap',行文='⋯'))
            前路径=路径
            旧文=条目.get('oldText')
            if 旧文 is not None:
                for 内容行 in 自身.拆分内容行(旧文):
                    行列表.append(差异行(种类='del',行文=内容行))
                    删行数=删行数+1
            新文=条目.get('newText')
            新文='' if 新文 is None else 新文
            for 内容行 in 自身.拆分内容行(新文):
                行列表.append(差异行(种类='add',行文=内容行))
                增行数=增行数+1
        return 行列表,增行数,删行数,len(路径集)

    def 计算复制文本(自身,行列表):
        '带 -/+ 与路径、缝前缀的整段文本'
        文本列=[]
        for 差异行项 in 行列表:
            if 差异行项.种类=='del':
                文本列.append('- '+差异行项.行文)
            elif 差异行项.种类=='add':
                文本列.append('+ '+差异行项.行文)
            else:
                文本列.append(差异行项.行文)
        return '\n'.join(文本列)

    def 计算差异行类名(自身,行种类):
        '行种类对应的类名'
        if 行种类=='del':
            return '差异行 差异删'
        if 行种类=='add':
            return '差异行 差异增'
        if 行种类=='path':
            return '差异行 差异径'
        return '差异行 差异隙'

    def 计算差异行前缀(自身,行种类):
        '行种类对应的前缀'
        if 行种类=='del':
            return '- '
        if 行种类=='add':
            return '+ '
        return ''
