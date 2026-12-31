'''目录形状、份额读取与列举导航。

宿主 dict 只在读函数里读一次；列举与路径辅助不碰页面，
刷新与节点由 目录浏览器 负责。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 文件夹选择器浏览器错误
if 仅类型检查:
    from ...宿主.目录选择器 import 目录项,目录列表

__all__=[
    '主目录名','慢扫描毫秒','草稿预览毫秒',
    '目录条目','目录列举','草稿读法','扫描记录','列举结果','目录规格',
    '目录规格工具','目录条目工具','目录列举工具','失败工具',
    '目录导航',
]

主目录名='主目录'#面包屑与新建框里主目录的显示名
慢扫描毫秒=300#列举超过这么久才亮加载提示，快盘不留中间帧
草稿预览毫秒=250#击键停顿这么久才按草稿跟随目录


################################ 数据 ################################

@数据类(frozen=True)
class 目录条目:
    '目录列表里的一项。隐藏项默认不显示'
    名称:str
    路径:str
    隐藏:bool


@数据类(frozen=True)
class 目录列举:
    '''宿主返回的一层目录。
    谱系是到这一层的完整链，主目录是宿主的家目录。
    分隔符按主目录路径判断，截断表示宿主只给了开头部分。
    '''
    路径:str
    主目录:str
    分隔符:str
    谱系:tuple
    条目:tuple
    截断:bool


@数据类(frozen=True)
class 草稿读法:
    '草稿拆成的目录部分与末段。目录为 None 表示还没写到任何目录'
    目录:str|None
    末段:str|None


@数据类(frozen=True)
class 扫描记录:
    '草稿跟随扫描记下的目录文本与宿主落下的路径，用来认出被改写过的拼法'
    目录:str
    落地:str


@数据类(frozen=True)
class 列举结果:
    '一次列举的结局。错误是给人看的一句话，序号是发出时的请求号'
    序号:int
    列举:目录列举|None
    错误:str|None


@数据类(frozen=True)
class 目录规格:
    '''一轮份额的只读形状。渲染只读这里。
    打开与忙碌已经归一成 bool，缺席时是假。
    两个目录操作、采纳、取消与页面能力都是必填回调。
    '''
    打开:bool
    忙碌:bool
    列举目录:object
    创建目录:object
    采纳:object
    取消:object
    页面能力:object


################################ 读外部数据 ################################

class 目录规格工具:
    '把目录浏览器份额读成 目录规格'

    @staticmethod
    def 读目录规格(属性:object)->目录规格:
        '''外部份额只在这里读一次。
        属性不是 dict 时抛 TypeError。
        open 缺席或为假时按关着处理，busy 同理按不忙处理。
        listDirectory、createDirectory、onPicked、onCancel 与 页面能力
        缺任何一个都抛 文件夹选择器浏览器错误。
        页面与 window 不进规格：页面能力由渲染器按组件声明补上。
        '''
        if type(属性) is not dict:
            raise TypeError('目录浏览器份额必须是 dict')
        必填=('listDirectory','createDirectory','onPicked','onCancel','页面能力')
        for 键 in 必填:
            if 属性.get(键) is None:
                raise 文件夹选择器浏览器错误('目录浏览器份额缺少 '+键)
        打开=bool(属性.get('open'))
        忙碌=bool(属性.get('busy'))
        return 目录规格(
            打开=打开,
            忙碌=忙碌,
            列举目录=属性['listDirectory'],
            创建目录=属性['createDirectory'],
            采纳=属性['onPicked'],
            取消=属性['onCancel'],
            页面能力=属性['页面能力'],
        )


class 目录条目工具:
    '读一项目录，并判断这一项这一轮画不画'

    @staticmethod
    def 读条目(值:目录项)->目录条目:
        '一项目录。宿主交回的是目录项对象'
        return 目录条目(名称=值.名称,路径=值.路径,隐藏=值.隐藏 is True)

    @staticmethod
    def 可显示(条目:目录条目,显示隐藏:bool,针:str)->bool:
        '隐藏项默认不显示。点开头的前缀会把对得上的隐藏项放出来'
        if 显示隐藏 or 条目.隐藏 is not True:
            return True
        return 针.startswith('.')


class 目录列举工具:
    '读一层目录，并据此算面包屑与草稿'

    @staticmethod
    def 读列举(值:目录列表)->目录列举:
        '宿主的一层目录只在这里读一次。交回的是目录列表对象'
        谱系=[]
        for 项 in 值.屑:
            谱系.append(目录条目工具.读条目(项))
        条目=[]
        for 项 in 值.条目:
            条目.append(目录条目工具.读条目(项))
        主目录=值.家目录
        return 目录列举(
            路径=值.路径,
            主目录=主目录,
            分隔符='\\' if '\\' in 主目录 else '/',
            谱系=tuple(谱系),
            条目=tuple(条目),
            截断=值.截断 is True,
        )

    @staticmethod
    def 展示面包屑(列举:目录列举,主目录标签:str)->tuple:
        '主目录子树从主目录标签起，外面用完整谱系'
        下标=-1
        序=0
        for 项 in 列举.谱系:
            if 项.路径==列举.主目录:
                下标=序
                break
            序+=1
        if 下标==-1:
            return 列举.谱系
        头=目录条目(名称=主目录标签,路径=列举.主目录,隐藏=False)
        return (头,)+列举.谱系[下标+1:]

    @staticmethod
    def 读草稿(列举:目录列举,草稿:str,已扫描:扫描记录|None)->草稿读法:
        '''草稿的目录部分，以及这一层是否用末段做前缀过滤。
        分隔符取自主目录：Windows 上两种斜杠都切开，POSIX 上反斜杠是名字。
        '''
        if 列举.分隔符=='\\':
            切=max(草稿.rfind('\\'),草稿.rfind('/'))
        else:
            切=草稿.rfind('/')
        if 切==-1:
            return 草稿读法(目录=None,末段=None)
        目录=草稿[:切+1]
        层目录=列举.路径
        if not 层目录.endswith(列举.分隔符):
            层目录=层目录+列举.分隔符
        应答=目录==层目录
        if not 应答 and 已扫描 is not None:
            if 已扫描.目录==目录 and 已扫描.落地==列举.路径:
                应答=True
        if 应答:
            return 草稿读法(目录=目录,末段=草稿[len(目录):])
        return 草稿读法(目录=目录,末段=None)


class 失败工具:
    '把宿主失败收成给人看的一句话'

    @staticmethod
    def 失败说明(错误:object)->str:
        '''宿主业务消息优先，否则用异常文本。
        宿主失败把业务码与说明挂在 rpcError 上：说明可能在 dict 里，
        也可能在对象属性上；两处都读不到时用异常自己的文字。
        '''
        挂载=vars(错误)
        if 'rpcError' in 挂载:
            远程=挂载['rpcError']
            if type(远程) is dict:
                消息=远程.get('message')
            else:
                消息=远程.message
            if type(消息) is str and 消息!='':
                return 消息
        return str(错误)


################################ 状态 ################################

class 目录导航:
    '列举与导航：从宿主列目录、落成两栏、维护浏览状态。混入 目录浏览器'

    def 清空状态(自身):
        '把这一轮浏览的本地状态清回初值。定时与键盘层不在这里清'
        自身.左层=None
        自身.选中=None
        自身.右层=None
        自身.加载中=False
        自身.慢扫描=False
        自身.错误=None
        自身.路径草稿=None
        自身.显示隐藏=False
        自身.文件夹草稿=None
        自身.创建中=False
        自身.创建错误=None
        自身.预览挂起=False
        自身.已扫描=None
        自身.已安排慢=None
        自身.已排草稿=False
        自身.上次草稿=None

    def 当前源(自身)->目录列举|None:
        '这一轮画的是哪一层：有右列用右列，否则左列'
        if 自身.右层 is not None:
            return 自身.右层
        return 自身.左层

    def 尾路径(自身)->str|None:
        '面包屑最后一层的路径。还没有层时 None'
        源=自身.当前源()
        if 源 is None:
            return None
        屑=目录列举工具.展示面包屑(源,主目录名)
        if len(屑)==0:
            return None
        return 屑[len(屑)-1].路径

    def 目标路径(自身)->str|None:
        '打开或新建所作用的目录：选中优先，否则当前层'
        if 自身.选中 is not None:
            return 自身.选中.路径
        if 自身.左层 is not None:
            return 自身.左层.路径
        return None

    def 新建目标名(自身)->str:
        '新建框里说的目标：选中的文件夹，否则当前层最后一节'
        if 自身.选中 is not None:
            return 自身.选中.名称
        if 自身.左层 is None:
            return ''
        屑=目录列举工具.展示面包屑(自身.左层,主目录名)
        if len(屑)==0:
            return 自身.左层.路径
        return 屑[len(屑)-1].名称

    ################################ 列举 ################################

    def 取代(自身)->int:
        '后来的操作作废上一次列举'
        自身.请求序号+=1
        return 自身.请求序号

    def 新控制器(自身):
        '重开慢扫描的静默窗'
        自身.慢扫描=False
        自身.扫描窗+=1

    def 启动列举(自身,路径:str|None)->列举结果:
        '作废上一次，再列这一层。路径空着就是主目录'
        序号=自身.取代()
        自身.新控制器()
        try:
            原始=自身.规格.列举目录(路径,None)
        except Exception as 原因:
            return 列举结果(序号=序号,列举=None,错误=失败工具.失败说明(原因))
        return 列举结果(序号=序号,列举=目录列举工具.读列举(原始),错误=None)

    def 落单栏(自身,目标:目录列举,关编辑:bool):
        '只留下目标这一层'
        自身.左层=目标
        自身.选中=None
        自身.右层=None
        自身.收尾着陆(关编辑)

    def 收尾着陆(自身,关编辑:bool):
        '这一次落地结束。提交的路径会关掉编辑'
        自身.加载中=False
        自身.慢扫描=False
        if 关编辑:
            自身.路径草稿=None
            return
        自身.错误=None

    def 着陆(自身,路径:str|None,关编辑:bool,宣告:bool):
        '列目标层。离开显示根两层以上且上一层对得上时一次落成两栏'
        发出=自身.启动列举(路径)
        自身.加载中=True
        if 宣告:
            自身.错误=None
        if 发出.错误 is not None:
            if 发出.序号!=自身.请求序号:
                return
            自身.加载中=False
            自身.慢扫描=False
            if 宣告:
                自身.错误=发出.错误
            return
        if 发出.序号!=自身.请求序号:
            return
        目标=发出.列举
        if not 关编辑 and 路径 is not None:
            自身.已扫描=扫描记录(目录=路径,落地=目标.路径)
        if len(目录列举工具.展示面包屑(目标,主目录名))<2:
            自身.落单栏(目标,关编辑)
            return
        if len(目标.谱系)<2:
            自身.落单栏(目标,关编辑)
            return
        父屑=目标.谱系[len(目标.谱系)-2]
        自身.新控制器()
        try:
            父列举=目录列举工具.读列举(自身.规格.列举目录(父屑.路径,None))
        except Exception:
            #上一层没列出来不展示这个错误：目标层已经可用，单栏就够
            if 发出.序号!=自身.请求序号:
                return
            自身.落单栏(目标,关编辑)
            return
        if 发出.序号!=自身.请求序号:
            return
        命中=None
        for 条目 in 父列举.条目:
            if 父列举.分隔符=='\\':
                if 条目.路径.lower()==目标.路径.lower():
                    命中=条目
                    break
                continue
            if 条目.路径==目标.路径:
                命中=条目
                break
        if 命中 is None:
            自身.落单栏(目标,关编辑)
            return
        自身.左层=父列举
        自身.选中=命中
        自身.右层=目标
        自身.收尾着陆(关编辑)

    def 导航(自身,路径:str|None=None):
        '提交一条路径。编辑关掉，失败要说出来'
        自身.着陆(路径,True,True)

    def 选定(自身,条目:目录条目):
        '立刻记上选中，再列它里面那一层'
        发出=自身.启动列举(条目.路径)
        自身.路径草稿=None
        自身.选中=条目
        自身.右层=None
        自身.加载中=True
        自身.错误=None
        if 发出.错误 is not None:
            if 发出.序号!=自身.请求序号:
                return
            自身.加载中=False
            自身.慢扫描=False
            自身.错误=发出.错误
            自身.选中=None
            return
        if 发出.序号!=自身.请求序号:
            return
        自身.右层=发出.列举
        自身.加载中=False
        自身.慢扫描=False

    def 取消路径编辑(自身):
        '作废编辑期间发出的列举，回到面包屑'
        自身.取代()
        自身.加载中=False
        自身.慢扫描=False
        自身.路径草稿=None
        自身.错误=None
        if 自身.右层 is None:
            自身.选中=None
        if 自身.左层 is None:
            自身.导航()
