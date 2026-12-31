'内容卡片：检索块、网页块与读块，渲染只算一棵描述'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import a,button,div,span,元素
lazy from ..组件 import 组件
lazy from ..品牌与图标.图标与画稿 import 材料图标
lazy from ..markdown import 样式_Markdown文本
lazy from ..markdown.渲染解析.Markdown文本 import 定稿渲染器
lazy from ..markdown.渲染解析.纯文本 import 视图描述器
lazy from .ansi import 文本度量工具
lazy from ...样式工具 import 剪贴板工具
lazy from ..样式_检索块 import 样式模块,所有样式
lazy from ..样式_网页块 import 样式模块 as 网页块样式模块,所有样式 as 网页块样式表
lazy from ..样式_读块 import 样式模块 as 读块样式模块,所有样式 as 读块样式表

__all__=[
    '检索块','网页块','读块',
    '默认检索最大行','默认读最大行',
    '网页链接工具',
    '所有样式',
]

网页块所有样式=网页块样式表+样式_Markdown文本.所有样式#答案里的 Markdown 要一起装
默认检索最大行=16
默认读最大行=16


@数据类(frozen=True)
class 检索匹配:
    '一条匹配行。lineNumber 缺席为 None，line 缺席为空串'
    行号:int|None=None
    行文:str=''


@数据类(frozen=True)
class 检索文件:
    '一个文件与它的匹配行。path 缺席为空串'
    路径:str=''
    匹配列:tuple=()


@数据类(frozen=True)
class 检索规格:
    '一轮检索的只读形状。kind 缺席按 matches，truncated/total 缺席按 0'
    种类:str='matches'
    路径列:tuple=()
    文件列:tuple=()
    截断:bool=False
    总计:int=0
    最大行:int=默认检索最大行
    附加类:str|None=None

    @classmethod
    def 从份额(类,属性:dict)->检索规格:
        '外部份额只在这里归一一次。files、paths 里的项必须是 dict'
        种类=属性.get('kind','matches')
        路径列=()
        #paths 只收成路径字符串
        if 种类=='paths':
            原始路径列=属性.get('paths')
            if 原始路径列 is None:
                原始路径列=[]
            if type(原始路径列) not in (list,tuple):
                raise TypeError('检索块的 paths 必须是 list 或 tuple')
            路径列=tuple(str(单个路径) for 单个路径 in 原始路径列)
            文件列=()
        else:
            #每个文件的 matches 逐条收成匹配行
            原始文件列=属性.get('files')
            if 原始文件列 is None:
                原始文件列=[]
            if type(原始文件列) not in (list,tuple):
                raise TypeError('检索块的 files 必须是 list 或 tuple')
            收窄文件列=[]
            for 单个文件 in 原始文件列:
                if type(单个文件) is not dict:
                    raise TypeError('检索块的每个文件必须是 dict')
                文件路径=单个文件.get('path')
                原始匹配列=单个文件.get('matches')
                if 原始匹配列 is None:
                    原始匹配列=[]
                if type(原始匹配列) not in (list,tuple):
                    raise TypeError('检索块每个文件的 matches 必须是 list 或 tuple')
                收窄匹配列=[]
                for 单条匹配 in 原始匹配列:
                    if type(单条匹配) is not dict:
                        raise TypeError('检索块的每条匹配必须是 dict')
                    行号=单条匹配.get('lineNumber')
                    行文=单条匹配.get('line')
                    收窄匹配列.append(检索匹配(
                        行号=行号,
                        行文=str('' if 行文 is None else 行文),
                    ))
                收窄文件列.append(检索文件(
                    路径=str('' if 文件路径 is None else 文件路径),
                    匹配列=tuple(收窄匹配列),
                ))
            文件列=tuple(收窄文件列)
        #截断、总计和封顶在形状末尾归一
        总计=属性.get('total')
        最大行=属性.get('maxLines')
        附加类=属性.get('class')
        return 类(
            种类=种类,
            路径列=路径列,
            文件列=文件列,
            截断=bool(属性.get('truncated')),
            总计=0 if 总计 is None else 总计,
            最大行=默认检索最大行 if 最大行 is None else 最大行,
            附加类=附加类 if type(附加类) is str and 附加类!='' else None,
        )

    def 命中数(自身)->int:
        'matches 数匹配行总和，paths 数路径条数'
        if 自身.种类=='paths':
            return len(自身.路径列)
        命中总数=0
        for 检索文件项 in 自身.文件列:
            命中总数=命中总数+len(检索文件项.匹配列)
        return 命中总数

    def 摘要文字(自身)->str:
        '截断时写显示 X / 共 N，再按种类补一句'
        计数文字=('显示 '+str(自身.命中数())+' / 共 '+str(自身.总计)) if 自身.截断 else str(自身.命中数())
        if 自身.种类=='paths':
            return 计数文字+' 个路径'
        return 计数文字+' 处匹配 · '+str(len(自身.文件列))+' 个文件'

    def 复制文本(自身)->str:
        '整段结果的原文，不受封顶与折叠影响'
        if 自身.种类=='paths':
            return '\n'.join(自身.路径列)
        文件块列=[]
        for 检索文件项 in 自身.文件列:
            行文本列=[检索文件项.路径]
            for 命中项 in 检索文件项.匹配列:
                行文本列.append(str(命中项.行号)+': '+命中项.行文)
            文件块列.append('\n'.join(行文本列))
        return '\n\n'.join(文件块列)

    def 展平行(自身,已折叠:set)->list:
        '折叠的文件组丢掉它的匹配行'
        if 自身.种类=='paths':
            return [检索行(种类='path',路径=单个路径) for 单个路径 in 自身.路径列]
        行列表=[]
        for 文件索引,检索文件项 in enumerate(自身.文件列):
            行列表.append(检索行(
                种类='file',
                路径=检索文件项.路径,
                计数=len(检索文件项.匹配列),
                索引=文件索引,
            ))
            if 文件索引 in 已折叠:
                continue
            for 命中项 in 检索文件项.匹配列:
                行列表.append(检索行(
                    种类='match',
                    行号=命中项.行号,
                    行文=命中项.行文,
                    文件索引=文件索引,
                ))
        return 行列表


@数据类(frozen=True)
class 检索行:
    '展平后的一行。path/file/match 三种'
    种类:str
    路径:str=''
    计数:int=0
    索引:int=-1
    行号:int|None=None
    行文:str=''
    文件索引:int=-1

    def 显示文字(自身)->str:
        '这一行该显示的字'
        if 自身.种类=='path':
            return 自身.路径
        if 自身.种类=='file':
            return 自身.路径+' ('+str(自身.计数)+')'
        行号文字='' if 自身.行号 is None else str(自身.行号)
        return 行号文字+': '+自身.行文


class 文件组行(button):
    '文件分组的头，按一下折叠或展开这一组'
    def __init__(自身,行文字:str,文件索引:int,点击回调:可调用):
        '回调按文件索引现造，折叠状态留在检索块上'
        super().__init__({
            'type':'button',
            'data-dsh-css':样式模块,
            '被点击时':点击回调(文件索引),
        },行文字)


class 匹配行(div):
    '路径或命中行。命中行要原样保留行内空白'
    def __init__(自身,行文字:str,是匹配:bool):
        '只有命中行需要 white-space:pre，路径行用默认折叠'
        行属性={'data-dsh-css':样式模块}
        if 是匹配:
            super().__init__(行属性,行文字,样式={'white-space':'pre'})
            return
        super().__init__(行属性,行文字)


class 检索块(组件):
    '检索结果卡片：摘要、文件分组、命中行、复制'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '只记份额；展开与折叠留到这一轮'
        super().__init__(属性)
        自身.已展开=False
        自身.已折叠=set()#折叠起来的文件组索引

    def 渲染(自身)->元素:
        '摘要、可见行与复制钮'
        规格=检索规格.从份额(自身.属性)
        可见行,度量=自身.计算可见行(规格)
        摘要=规格.摘要文字()
        #隐藏行大于零时摘要才能点开
        if 度量.隐藏>0:
            摘要节点=button({
                'type':'button',
                'class':'摘要',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_摘要,
            },摘要)
        else:
            摘要节点=div({
                'class':'摘要',
                'data-dsh-css':样式模块,
            },摘要)
        类名='检索块'
        if 规格.附加类 is not None:
            类名=类名+' '+规格.附加类
        #文件头和命中行分开造
        行节点列=[]
        for 检索行项 in 可见行:
            行文字=检索行项.显示文字()
            if 检索行项.种类=='file':
                行节点列.append(文件组行(行文字,检索行项.索引,自身.构造文件组回调))
            else:
                行节点列.append(匹配行(行文字,检索行项.种类=='match'))
        return div({'class':类名,'data-dsh-css':样式模块},
            摘要节点,
            div({'data-dsh-css':样式模块},*行节点列),
            button({
                'type':'button',
                'data-dsh-css':样式模块,
                'aria-label':'复制',
                '被点击时':自身.点击_复制按钮,
            },材料图标('content_copy')),
        )

    def 计算可见行(自身,规格:检索规格)->tuple:
        '封顶后的头、补上的文件头与尾'
        行列表=规格.展平行(自身.已折叠)
        度量=文本度量工具.头尾封顶(len(行列表),规格.最大行,自身.已展开)
        头行=行列表[:度量.头行] if 度量.已封顶 else 行列表
        自然尾行=行列表[len(行列表)-度量.尾行:] if 度量.已封顶 else []
        尾首行=自然尾行[0] if len(自然尾行)>0 else None
        补上的文件头=None
        if 尾首行 is not None and 尾首行.种类=='match':
            所属文件=尾首行.文件索引
            头已带文件头=False
            for 检索行项 in 头行:
                if 检索行项.种类=='file' and 检索行项.索引==所属文件:
                    头已带文件头=True
                    break
            if 头已带文件头 is False:
                for 检索行项 in 行列表:
                    if 检索行项.种类=='file' and 检索行项.索引==所属文件:
                        补上的文件头=检索行项
                        break
        尾行=自然尾行[1:] if 补上的文件头 is not None else 自然尾行
        可见行=list(头行)
        if 补上的文件头 is not None:
            可见行.append(补上的文件头)
        可见行.extend(尾行)
        return 可见行,度量

    def 构造文件组回调(自身,文件索引:int)->可调用:
        '这一组文件头要的点击回调'
        def 点击_文件组(_事件:JavaScript对象|None=None):
            '折叠或展开这一组'
            if 文件索引 in 自身.已折叠:
                自身.已折叠.discard(文件索引)
            else:
                自身.已折叠.add(文件索引)
            自身.刷新()
        return 点击_文件组

    def 点击_摘要(自身,_事件:JavaScript对象|None=None):
        '封顶时展开或收起'
        自身.已展开=not 自身.已展开
        自身.刷新()

    def 点击_复制按钮(自身,_事件:JavaScript对象|None=None):
        '把整段检索结果写进剪贴板。宿主拒收时什么都不做'
        剪贴板工具.写剪贴板(检索规格.从份额(自身.属性).复制文本())


@数据类(frozen=True)
class 网页来源:
    '一条搜索来源。标题、摘要、日期缺席为 None'
    网址:str=''
    标题:str|None=None
    摘要:str|None=None
    日期:str|None=None


class 网页链接工具:
    '网页块里链接的白名单判断与可见标签'
    @staticmethod
    def 计算安全链接(网址:object)->str|None:
        '仅 http(s) 原样返回，其余给 None，调用点据此退回纯文本'
        if type(网址) is not str or 网址=='':
            return None
        小写网址=网址.lower()
        if 小写网址.startswith('http://') or 小写网址.startswith('https://'):
            return 网址
        return None

    @staticmethod
    def 计算链接标签(网址:str,标题:str|None)->str:
        '有标题用标题，否则用主机名，主机名为空时退回原文'
        if type(标题) is str and 标题!='':
            return 标题
        去掉协议=网址.split('://',1)[-1]
        主机名=去掉协议.split('/',1)[0].split('?',1)[0].split('#',1)[0]
        return 主机名 if 主机名!='' else 网址


@数据类(frozen=True)
class 网页规格:
    '一轮网页卡的只读形状。kind 只认 fetch，其余按 search'
    种类:str='search'
    网址:str=''
    状态码:int|None=None
    答案:str=''
    来源列:tuple=()
    附加类:str|None=None

    @classmethod
    def 从份额(类,属性:dict)->网页规格:
        '外部份额只在这里归一一次。sources 的每一项必须是 dict'
        种类='fetch' if 属性.get('kind')=='fetch' else 'search'
        原网址=属性.get('url')
        原答案=属性.get('answer')
        原来源=属性.get('sources')
        if 原来源 is None:
            原来源=[]
        if type(原来源) not in (list,tuple):
            raise TypeError('网页块的 sources 必须是 list 或 tuple')
        来源列=[]
        #每条来源分开收标题、摘要和日期
        for 来源项 in 原来源:
            if type(来源项) is not dict:
                raise TypeError('网页块的每条来源必须是 dict')
            网址=来源项.get('url')
            标题=来源项.get('title')
            if type(标题) is not str or 标题=='':
                标题=None
            摘要=来源项.get('snippet')
            if type(摘要) is not str or 摘要=='':
                摘要=None
            日期=来源项.get('publishedAt')
            if 日期 is not None:
                日期=str(日期)
                if 日期=='':
                    日期=None
            来源列.append(网页来源(
                网址=str('' if 网址 is None else 网址),
                标题=标题,
                摘要=摘要,
                日期=日期,
            ))
        附加类=属性.get('class')
        if type(附加类) is not str or 附加类=='':
            附加类=None
        return 类(
            种类=种类,
            网址=str('' if 原网址 is None else 原网址),
            状态码=属性.get('statusCode'),
            答案=str('' if 原答案 is None else 原答案),
            来源列=tuple(来源列),
            附加类=附加类,
        )


class 抓取区(div):
    '抓取结果：链接或纯文本，再加状态码'
    def __init__(自身,规格:网页规格):
        '地址不在白名单就退回纯文本，状态码另起一行'
        子节点列=[]
        安全址=网页链接工具.计算安全链接(规格.网址)
        if 安全址 is not None:
            子节点列.append(a({'href':安全址,'target':'_blank'},规格.网址))
        elif 规格.网址!='':
            子节点列.append(div({},规格.网址))
        if 规格.状态码 is not None:
            子节点列.append(div({},str(规格.状态码)))
        super().__init__({},*子节点列)


class 来源行(div):
    '一条来源：序号、链接或纯文本、摘要、日期四段'
    def __init__(自身,序号:int,来源项:网页来源):
        '摘要与日期缺席时不出那一段'
        来源标签=网页链接工具.计算链接标签(来源项.网址,来源项.标题)
        安全址=网页链接工具.计算安全链接(来源项.网址)
        子节点列=[div({},str(序号+1))]
        if 安全址 is not None:
            子节点列.append(a({'href':安全址,'target':'_blank'},来源标签))
        elif 来源标签!='':
            子节点列.append(div({},来源标签))
        if 来源项.摘要 is not None:
            子节点列.append(div({},来源项.摘要))
        if 来源项.日期 is not None:
            子节点列.append(div({},来源项.日期))
        super().__init__({},*子节点列)


class 检索区(div):
    '检索答案：Markdown 正文在前，来源行在后'
    def __init__(自身,规格:网页规格):
        子节点列=[]
        if 规格.答案!='':
            子节点列.append(div({
                'class':'markdown',
                'data-dsh-css':样式_Markdown文本.样式模块,
            },*视图描述器.描述视图(定稿渲染器.定稿渲染(规格.答案))))
        来源行列=[来源行(序号,来源项) for 序号,来源项 in enumerate(规格.来源列)]
        子节点列.append(div({},*来源行列))
        super().__init__({},*子节点列)


class 网页块(组件):
    '抓取或检索的网页答案卡片'
    __样式表__=网页块所有样式

    def 渲染(自身)->元素:
        '按种类铺抓取链接或检索答案，两种形态互斥'
        规格=网页规格.从份额(自身.属性)
        类名='网页块'
        if 规格.附加类 is not None:
            类名=类名+' '+规格.附加类
        if 规格.种类=='fetch':
            子节点列=[抓取区(规格)]
        else:
            子节点列=[检索区(规格)]
        return div({'class':类名,'data-dsh-css':网页块样式模块},*子节点列)


@数据类(frozen=True)
class 读行:
    '一行窗口输出。number 缺席为 None，text 缺席为空串'
    行号:int|None=None
    行文:str=''


@数据类(frozen=True)
class 读块规格:
    '一轮读块的只读形状。label/lang 缺席为 None，class 缺席为 None'
    行列表:tuple=()
    总行:int=0
    最大行:int=默认读最大行
    标签:str|None=None
    语言:str|None=None
    附加类:str|None=None

    @classmethod
    def 从份额(类,属性:dict)->读块规格:
        '外部份额只在这里归一一次。lines 的每一项必须是 dict'
        原始行列表=属性.get('lines')
        if 原始行列表 is None:
            原始行列表=[]
        if type(原始行列表) not in (list,tuple):
            raise TypeError('读块的 lines 必须是 list 或 tuple')
        读行列=[]
        for 原始行项 in 原始行列表:
            if type(原始行项) is not dict:
                raise TypeError('读块的每一行必须是 dict')
            行文=原始行项.get('text')
            读行列.append(读行(
                行号=原始行项.get('number'),
                行文=str('' if 行文 is None else 行文),
            ))
        总行=属性.get('totalLines')
        最大行=属性.get('maxLines')
        标签=属性.get('label')
        语言=属性.get('lang')
        附加类=属性.get('class')
        return 类(
            行列表=tuple(读行列),
            总行=0 if 总行 is None else 总行,
            最大行=默认读最大行 if 最大行 is None else 最大行,
            标签=标签 if type(标签) is str and 标签!='' else None,
            语言=None if 语言 is None else str(语言),
            附加类=附加类 if type(附加类) is str and 附加类!='' else None,
        )

    def 复制文本(自身)->str:
        '窗口原文，每行一段'
        return '\n'.join(读行项.行文 for 读行项 in 自身.行列表)


class 读行节点(div):
    '读块的一行：行号槽与正文'
    def __init__(自身,读行项:读行):
        super().__init__({'class':'行','data-dsh-css':读块样式模块},
            span({'class':'槽','data-dsh-css':读块样式模块},
                '' if 读行项.行号 is None else str(读行项.行号)),
            span({'class':'正文','data-dsh-css':读块样式模块},读行项.行文))


class 读块(组件):
    '文件读取卡片：行号、内容、复制与展开'
    __样式表__=读块样式表

    def __init__(自身,属性:dict):
        '只记份额；展开留到这一轮'
        super().__init__(属性)
        自身.已展开=False

    def 渲染(自身)->元素:
        '标签、语言、窗口计数、行、封顶按钮与复制钮'
        规格=读块规格.从份额(自身.属性)
        行列表=规格.行列表
        度量=文本度量工具.头尾封顶(len(行列表),规格.最大行,自身.已展开)
        头行=行列表[:度量.头行] if 度量.已封顶 else 行列表
        尾行=行列表[len(行列表)-度量.尾行:] if 度量.已封顶 else []
        子节点列=[]
        if 规格.标签 is not None:
            子节点列.append(div({'data-dsh-css':读块样式模块},规格.标签))
        if 规格.语言 is not None:
            子节点列.append(div({'data-dsh-css':读块样式模块},规格.语言))
        #窗口比总行短时才写计数
        if len(行列表)<规格.总行:
            子节点列.append(div({
                'data-dsh-css':读块样式模块,
            },'显示 '+str(len(行列表))+' / '+str(规格.总行)+' 行'))
        #头行之后才放封顶按钮和尾行
        子节点列.append(div({},*[读行节点(读行项) for 读行项 in 头行]))
        if 度量.隐藏>0:
            子节点列.append(button({
                'type':'button',
                'data-dsh-css':读块样式模块,
                '被点击时':自身.点击_切换按钮,
            },'… '+str(度量.隐藏)))
        子节点列.append(div({},*[读行节点(读行项) for 读行项 in 尾行]))
        if len(行列表)>0:
            子节点列.append(button({
                'type':'button',
                'data-dsh-css':读块样式模块,
                'aria-label':'复制',
                '被点击时':自身.点击_复制按钮,
            },材料图标('content_copy')))
        类名='读块'
        if 规格.附加类 is not None:
            类名=类名+' '+规格.附加类
        return div({'class':类名,'data-dsh-css':读块样式模块},*子节点列)

    def 点击_切换按钮(自身,_事件:JavaScript对象|None=None):
        '封顶时展开或收起'
        自身.已展开=not 自身.已展开
        自身.刷新()

    def 点击_复制按钮(自身,_事件:JavaScript对象|None=None):
        '把窗口原文写进剪贴板。宿主拒收时什么都不做'
        剪贴板工具.写剪贴板(读块规格.从份额(自身.属性).复制文本())

