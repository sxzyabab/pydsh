'发现指令文件，并按字节上限读取。三分状态：present 是普通文件，absent 是确认没有，unavailable 是暂时读不到，不能当成没有。位置键、候选组、基线的定义在 .namespace 的渲染模块'
import os,stat,math
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from ...基础设施.通用工具 import utf8字节数,相对正斜杠路径
from ...工具.主目录路径 import 主目录展示
from .配置 import 解析配置,解析发现配置,智能体主目录展示
from .异常 import 智能体命令错误
from .摘要 import 去空白指令摘要
from ...文件系统.文件系统 import 文件系统错误,路径不存在
from .渲染 import (
    拆开位置键,
    从展示路径得到所在目录,
    计算候选组,
    转义项目展示路径,
    渲染基线并列出纳入的文件,
    渲染选项,
    指令文件,
    用户全局目录,
    用户全局目录列表,
    用户全局文件,
)

@数据类(frozen=True)
class 全局根记录:
    '一个用户全局目录。目录名用来对位置键，家目录和展示是两条不同的拼法'
    目录:str
    家目录:str
    展示:str

@数据类(frozen=True)
class 探测信息:
    '一次 present 探测带回来的大小、稳定目标和版本。缺席的是 None'
    大小:object=None
    目标:object=None
    版本:object=None

@数据类(frozen=True)
class 三分状态:
    '一次存在探测。信息只在种类为 present 时有，内容来自宿主或文件系统'
    种类:str
    信息:object=None

@数据类(frozen=True)
class 位置路径:
    '一个位置键落到的绝对路径和展示路径'
    绝对路径:str
    展示路径:str

@数据类(frozen=True)
class 位置探测:
    '某个位置键上的探测。文件只在种类为 present 时有'
    种类:str
    文件:object=None

@数据类(frozen=True)
class 基线文件集:
    '一次基线加载。渲染仍是模型看见的那份 dict'
    渲染:object
    观察:list
    去重:list
    纳入:object

def 是否缺失路径错误(错误):
    '宿主 ENOENT 或 ENOTDIR。这是确认没有，和暂时读不到要分开'
    return isinstance(错误,FileNotFoundError)

def 用宿主读取文件三分状态(路径,信号=None):
    '没有提供方时用宿主 stat。非普通文件算 absent'
    try:
        路径元数据=os.stat(路径)
        if not stat.S_ISREG(路径元数据.st_mode):
            return 三分状态('absent')
        return 三分状态('present',探测信息(路径元数据.st_size))
    except OSError as 错误:
        return 三分状态('absent') if 是否缺失路径错误(错误) else 三分状态('unavailable')

def 用提供方读取文件三分状态(路径,文件系统,信号=None):
    '先解析稳定目标再取状态。提供方抛错一律算 unavailable，不把失败当成没有'
    try:
        稳定目标=文件系统.解析(路径)
        路径元数据=文件系统.状态(稳定目标)
        if 路径元数据 is None or 路径元数据['type']!='file':
            return 三分状态('absent')
        大小=路径元数据['size'] if 'size' in 路径元数据 else None
        return 三分状态('present',探测信息(大小,稳定目标,路径元数据['version']))
    except 文件系统错误:
        return 三分状态('unavailable')

def 读取文件三分状态(路径,文件系统=None,信号=None):
    '没有提供方走宿主，有提供方走提供方'
    return 用宿主读取文件三分状态(路径,信号) if 文件系统 is None else 用提供方读取文件三分状态(路径,文件系统,信号)

def 是否缺失提供方路径错误(错误):
    '提供方的路径不存在才是确认没有。不是目录不算没有'
    return isinstance(错误,路径不存在)

def 根标记是否存在(路径,文件系统=None,信号=None):
    '确认缺失为假。其他失败上抛，发现项目根必须停，不能换成别的目录'
    if 文件系统 is not None:
        try:
            稳定目标=文件系统.解析(路径)
            return 文件系统.状态(稳定目标) is not None
        except 文件系统错误 as 错误:
            if 是否缺失提供方路径错误(错误):
                return False
            raise
    try:
        os.stat(路径)
        return True
    except OSError as 错误:
        if 是否缺失路径错误(错误):
            return False
        raise

def 寻找项目根(工作目录,项目根标记,文件系统=None,信号=None):
    '从工作目录向上，找到第一个含有根标记的目录。一个标记都没有时回到工作目录'
    当前目录=os.path.abspath(工作目录)
    while True:
        for 标记名 in 项目根标记:
            if 根标记是否存在(os.path.join(当前目录,标记名),文件系统,信号):
                return 当前目录
        上级目录=os.path.dirname(当前目录)
        if 上级目录==当前目录:
            return os.path.abspath(工作目录)
        当前目录=上级目录

def 列出从外层走到内层(外层目录,内层目录):
    '两端都在，外层在前。走到文件系统根还没碰上外层就停'
    向上收集的目录=[]
    当前目录=os.path.abspath(内层目录)
    外层绝对路径=os.path.abspath(外层目录)
    while 当前目录!=外层绝对路径:
        向上收集的目录.append(当前目录)
        上级目录=os.path.dirname(当前目录)
        if 上级目录==当前目录:
            break
        当前目录=上级目录
    向上收集的目录.append(外层绝对路径)
    向上收集的目录.reverse()
    return 向上收集的目录

def 列出工作目录到触及文件之间的目录(工作目录,触及路径):
    '不含工作目录本身。触及文件不在工作目录里面时为空'
    工作目录绝对路径=os.path.abspath(工作目录)
    if os.path.isabs(触及路径):
        目标路径=os.path.abspath(触及路径)
    else:
        目标路径=os.path.abspath(os.path.join(工作目录绝对路径,触及路径))
    目标目录=os.path.dirname(目标路径)
    相对路径=os.path.relpath(目标目录,工作目录绝对路径)
    if 相对路径=='.' or 相对路径.startswith('..') or os.path.isabs(相对路径):
        return []
    return 列出从外层走到内层(工作目录绝对路径,目标目录)[1:]

def 计算相对展示路径(项目根,路径):
    '相对项目根，并且首段不得占用 user-global、agents-global 这两个目录名'
    return 转义项目展示路径(相对正斜杠路径(路径,项目根))

def 列出用户全局根(家目录配置):
    '家目录在前，共享智能体根在后。这个顺序决定谁先占领重复内容'
    用户全局根记录=[]
    for 目录名 in 用户全局目录列表:
        if 目录名==用户全局目录:
            用户全局根记录.append(全局根记录(目录名,家目录配置.家目录,主目录展示(家目录配置.家目录)))
        else:
            用户全局根记录.append(全局根记录(目录名,家目录配置.智能体家目录,智能体主目录展示(家目录配置.智能体家目录)))
    return 用户全局根记录

def 列出目录里存在的指令文件(目录,项目根,候选文件名,文件系统=None,信号=None):
    '按给出的文件名顺序，收集这个目录里状态为 present 的指令文件'
    这个目录里存在的文件=[]
    for 文件名 in 候选文件名:
        路径=os.path.join(目录,文件名)
        存在状态=读取文件三分状态(路径,文件系统,信号)
        种类=存在状态.种类
        if 种类=='present':
            信息=存在状态.信息
            这个目录里存在的文件.append(指令文件(
                路径,
                计算相对展示路径(项目根,路径),
                None,
                信息.大小,
                信息.目标,
                信息.版本,
            ))
            continue
        if 种类 in ('absent','unavailable'):
            continue
        raise 智能体命令错误('StatFileProbe 走到了不该到的分支')#种类只有这三档，走到这里说明前面漏了档
    return 这个目录里存在的文件

def 发现指令文件(选项,文件系统=None):
    '先两个用户全局根，再从项目根走到工作目录。绝对路径相同的只留第一次'
    发现配置=解析发现配置(选项)
    发现到的指令文件=[]
    已经见过的绝对路径=set()
    def 按绝对路径收进(这份文件):
        '绝对路径已经见过就跳过'
        if 这份文件.绝对路径 in 已经见过的绝对路径:
            return
        已经见过的绝对路径.add(这份文件.绝对路径)
        发现到的指令文件.append(这份文件)
    for 用户全局根 in 列出用户全局根(发现配置):
        绝对路径=os.path.join(用户全局根.家目录,用户全局文件)
        调用方信号=选项['signal'] if 'signal' in 选项 else None
        存在状态=读取文件三分状态(绝对路径,文件系统,调用方信号)
        种类=存在状态.种类
        if 种类=='present':
            信息=存在状态.信息
            按绝对路径收进(指令文件(
                绝对路径,
                用户全局根.展示+'/'+用户全局文件,
                None,
                信息.大小,
                信息.目标,
                信息.版本,
            ))
        elif 种类 in ('absent','unavailable'):
            pass
        else:
            raise 智能体命令错误('StatFileProbe 走到了不该到的分支')
    工作目录=os.path.abspath(选项['cwd'])
    项目根=选项['projectRoot'] if 'projectRoot' in 选项 else None
    if 项目根 is None:
        项目根=寻找项目根(工作目录,发现配置.项目根标记,文件系统,选项['signal'] if 'signal' in 选项 else None)
    for 目录 in 列出从外层走到内层(项目根,工作目录):
        for 这一批候选文件名 in (发现配置.指令文件候选,发现配置.本地指令文件候选):
            for 指令文件 in 列出目录里存在的指令文件(目录,项目根,这一批候选文件名,文件系统,选项['signal'] if 'signal' in 选项 else None):
                按绝对路径收进(指令文件)
    return 发现到的指令文件

def 发现基线指令文件(选项):
    '只要绝对路径和展示路径，不带 stat 附带的大小和版本'
    return [指令文件(发现项.绝对路径,发现项.展示路径) for 发现项 in 发现指令文件(选项)]

def 逐块读取宿主文本(路径,信号=None):
    '按 64KiB 产出文本。调用方会传入信号，当前读取不看它'
    with open(路径,'r',encoding='utf-8') as 句柄:
        while True:
            这块文本=句柄.read(65536)
            if 这块文本=='':
                break
            yield 这块文本

def 按字节上限读取正文(指令文件,单文件字节上限,文件系统=None,信号=None):
    '超限、文件消失或读不出来时为 None。调用方把 None 当成这份候选不可用'
    文件字节数=指令文件.大小
    if 文件字节数 is not None and 文件字节数>单文件字节上限:
        return None
    try:
        稳定目标=指令文件.目标
        if 文件系统 is None or 稳定目标 is None:
            文本块=逐块读取宿主文本(指令文件.绝对路径,信号)
        else:
            文本块=文件系统.流文本(稳定目标)
        文本片段=[]
        累计字节数=0
        for 这块文本 in 文本块:
            累计字节数+=utf8字节数(这块文本)
            if 累计字节数>单文件字节上限:
                return None
            文本片段.append(这块文本)
        return ''.join(文本片段)
    except (OSError,文件系统错误):
        return None

def 按候选组去掉内容重复的文件(读出正文的文件):
    '同一候选组里，去掉首尾空白后内容与更早文件相同的，丢掉较晚的那份。两个用户全局目录算同一组'
    每个候选组已保留的内容指纹={}
    去重后留下的文件=[]
    for 指令文件 in 读出正文的文件:
        候选组=计算候选组(从展示路径得到所在目录(指令文件.展示路径))
        if 候选组 not in 每个候选组已保留的内容指纹:
            每个候选组已保留的内容指纹[候选组]=set()
        内容指纹=去空白指令摘要(指令文件.内容)
        if 内容指纹 in 每个候选组已保留的内容指纹[候选组]:
            continue
        每个候选组已保留的内容指纹[候选组].add(内容指纹)
        去重后留下的文件.append(指令文件)
    return 去重后留下的文件

def 加载基线与读到的文件(选项,文件系统=None):
    '加载一份基线，以及渲染后留下的文件。预算或单文件上限不是正有限数时为 None'
    运行时配置=解析配置(选项)
    if 运行时配置.最大字节<=0 or not (运行时配置.最大字节==运行时配置.最大字节):
        return None
    if not math.isfinite(运行时配置.最大字节):
        return None
    if 运行时配置.最大源字节<=0 or not math.isfinite(运行时配置.最大源字节):
        return None
    发现到的指令文件=发现指令文件(选项,文件系统)
    读出正文的文件=[]
    for 发现项 in 发现到的指令文件:
        正文=按字节上限读取正文(发现项,运行时配置.最大源字节,文件系统,选项['signal'] if 'signal' in 选项 else None)
        if 正文 is not None:
            读出正文的文件.append(替换(发现项,内容=正文))
    去重后留下的文件=按候选组去掉内容重复的文件(读出正文的文件)
    if len(去重后留下的文件)==0:
        if ('replacePreviousBaseline' not in 选项) or 选项['replacePreviousBaseline'] is not True:
            return None
        渲染结果=渲染基线并列出纳入的文件([],渲染选项(运行时配置.最大字节,True))
        return 基线文件集(渲染结果.渲染,[],[],渲染结果.纳入)
    替换先前=选项['replacePreviousBaseline'] if 'replacePreviousBaseline' in 选项 else None
    渲染结果=渲染基线并列出纳入的文件(去重后留下的文件,渲染选项(运行时配置.最大字节,替换先前))
    去重后留下的绝对路径=set(发现项.绝对路径 for 发现项 in 去重后留下的文件)
    内容重复的文件=[发现项 for 发现项 in 读出正文的文件 if 发现项.绝对路径 not in 去重后留下的绝对路径]
    return 基线文件集(渲染结果.渲染,读出正文的文件,内容重复的文件,渲染结果.纳入)

def 加载基线指令(选项,文件系统=None):
    '只要渲染给模型的那一段。什么都加载不了时为 None'
    基线载荷=加载基线与读到的文件(选项,文件系统)
    return None if 基线载荷 is None else 基线载荷.渲染

def 算出位置对应的文件路径(位置键,项目根,运行时配置):
    '用户全局目录用对应家目录，其余目录相对项目根'
    目录与文件名=拆开位置键(位置键)
    目录=目录与文件名.目录
    候选文件名=目录与文件名.候选文件名
    命中的用户全局根=None
    for 用户全局根 in 列出用户全局根(运行时配置):
        if 用户全局根.目录==目录:
            命中的用户全局根=用户全局根
            break
    if 命中的用户全局根 is not None:
        绝对目录=命中的用户全局根.家目录
    elif 目录=='.':
        绝对目录=项目根
    else:
        绝对目录=os.path.join(项目根,目录)
    绝对路径=os.path.join(绝对目录,候选文件名)
    if 命中的用户全局根 is None:
        展示路径=计算相对展示路径(项目根,绝对路径)
    else:
        展示路径=命中的用户全局根.展示+'/'+候选文件名
    return 位置路径(绝对路径,展示路径)

def 查看位置上的指令文件(位置键,项目根,运行时配置,文件系统,信号=None):
    '返回三分状态。present 时 file 里带绝对路径、展示路径、目标和版本'
    位置上的路径=算出位置对应的文件路径(位置键,项目根,运行时配置)
    绝对路径=位置上的路径.绝对路径
    try:
        稳定目标=文件系统.解析(绝对路径)
        路径元数据=文件系统.状态(稳定目标)
    except 文件系统错误:
        return 位置探测('unavailable')
    if 路径元数据 is None or 路径元数据['type']!='file':
        return 位置探测('absent')
    大小=路径元数据['size'] if 'size' in 路径元数据 else None
    return 位置探测('present',指令文件(
        绝对路径,
        位置上的路径.展示路径,
        None,
        大小,
        稳定目标,
        路径元数据['version'],
    ))

def 按上限读取位置上的指令(指令文件,单文件字节上限,文件系统,信号=None):
    '读成功时带上探测当时的版本。不可用时为 None'
    正文=按字节上限读取正文(指令文件,单文件字节上限,文件系统,信号)
    if 正文 is None:
        return None
    return 替换(指令文件,内容=正文)
