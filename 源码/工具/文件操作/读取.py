'''文件操作的共用规格与读取侧：请求形状、机器描述、容量预算、元数据形状与版本守卫、路径解析、
行尾与 UTF-8 文本规则、字面量编辑匹配，以及解析、状态、链接状态、列举、读文本、流式步进、读字节七个操作。
写入侧在 变更，分派在 调度；两侧共用这里的容量、元数据、路径与解码判据
'''
import os,re,stat
from dataclasses import dataclass
from ...文件系统.文件系统 import (
    路径不存在,不是目录,不是文本,不是普通文件,文件过大,
    版本过期,尚未观察,编辑未找到,编辑不唯一,
)
from .异常 import 构造失败,是否缺失错误,分类错误,文件操作错误

消息边距字节=4096#一条结果消息里正文之外的开销，容量换算先扣掉它
采样字节数=8192#文本读取只检查开头这些字节里的 NUL；整文件读取与流式步进共用同一长度，两者才判得一样
行尾采样字符数=4096#判定写回风格只看前这些字符，上游按同一长度定行尾
条目开销码元=96#列举结果每个条目的键名、类型、版本与权限字段约占的码元，上游按这个数预算
上级分量=re.compile(r'(?:^|[\\/])\.\.(?:[\\/]|$)')#拼写里出现 .. 段就保留未归一形态，与本地后端同一条判据
盘符相对基=re.compile(r'^[A-Za-z]:(?![\\/])')#Windows 上 C:Users 这种基是盘符相对，再接进程目录会解析到别处

################################ 请求与机器 ################################

@dataclass(frozen=True)
class 操作限制:
    '一次文件操作结果允许的消息字节数'
    最大消息字节:int

@dataclass(frozen=True)
class 沙箱守卫:
    '''移动操作在发布任何东西之前对源做的写权限检查。

    模式只进拒绝文案；可写是按那台机器的政策解析真实路径之后的判定，由环境一侧给出
    '''
    模式:str
    可写:object

@dataclass(frozen=True)
class 操作环境:
    '文件所在机器的最小描述。工作目录是相对请求的最后落点，限制与沙箱可以缺省'
    工作目录:str
    平台:str
    限制:操作限制|None=None
    沙箱:沙箱守卫|None=None

################################ 容量 ################################

def 码元数(文本):
    '按 UTF-16 码元计字符串长度，一个辅助平面字符算两个，与线协议一致'
    return len(文本.encode('utf-16-le'))//2

def 可容纳(单位数,限制):
    '一个结果是否装得进连接：每个码元最多两字节，再留出消息其余部分的边距'
    if 限制 is None:
        return True
    return 单位数*2+消息边距字节<=限制.最大消息字节

def 超出承载(动词,展示):
    '结果比环境连接能承载的更大。列举与读写共用这一条，调用方按码不需要区分是哪一种'
    return 构造失败(文件过大,f'不能{动词}「{展示}」：结果超过环境连接能承载的大小')

################################ 元数据 ################################

def 版本号(信息):
    '设备号、inode、大小、mtime、ctime 合成版本令牌；任一项变化就是新版本'
    return f'{信息.st_dev}:{信息.st_ino}:{信息.st_size}:{信息.st_mtime_ns}:{信息.st_ctime_ns}'

def 判定条目类型(信息):
    '一次元数据读取报告的类型，最具体的分类在前'
    if stat.S_ISLNK(信息.st_mode):
        return 'symlink'
    if stat.S_ISREG(信息.st_mode):
        return 'file'
    if stat.S_ISDIR(信息.st_mode):
        return 'directory'
    return 'other'

def 描述信息(信息):
    '元数据收成跨线的 dict：版本、类型、字节数与低 9 位权限'
    return {'version':版本号(信息),'type':判定条目类型(信息),'size':信息.st_size,'mode':stat.S_IMODE(信息.st_mode)}

def 探测状态(路径,展示,跟随=True):
    '''跟随或不跟随末段的元数据读取。

    不存在是 None：ENOENT，以及文件值路径中间段给出的 ENOTDIR，都算不存在而不是读取故障
    '''
    try:
        return os.stat(路径) if 跟随 else os.lstat(路径)
    except OSError as 错误:
        if 是否缺失错误(错误):
            return None
        raise 分类错误('读取元数据',展示,错误)

################################ 版本守卫 ################################

def 已变更(动词,展示):
    '文件在读取之后被改过。缺失也走这一条，因为读过的目标消失同样使这次变更失效'
    return 构造失败(版本过期,f'不能{动词}「{展示}」：文件在读取之后已改变')

def 要求普通文件(路径,展示,动词,期望版本):
    '取一个必须是普通文件的目标状态；缺失或版本不符都算读取之后已改变'
    既有=探测状态(路径,展示)
    if 既有 is None:
        raise 已变更(动词,展示)
    if not stat.S_ISREG(既有.st_mode):
        raise 构造失败(不是普通文件,f'不能{动词}「{展示}」：不是普通文件')
    if 期望版本 is not None and 版本号(既有)!=期望版本:
        raise 已变更(动词,展示)
    return 既有

def 校验写目标(路径,展示,期望):
    '''写意图校验：类型、版本与是否先读过。

    createIfAbsent 只允许目标不存在，replaceIfVersion 要求版本没变；
    没有期望就是无条件覆盖，那是上游写文本与写字节允许的第三种情形
    '''
    既有=探测状态(路径,展示)
    if 既有 is not None and not stat.S_ISREG(既有.st_mode):
        raise 构造失败(不是普通文件,f'不能写入「{展示}」：不是普通文件')
    if 期望 is None:
        return 既有
    种类=期望['kind']
    if 种类=='replaceIfVersion':
        if 既有 is None:
            raise 构造失败(版本过期,f'不能写入「{展示}」：文件已不存在')
        if 版本号(既有)!=期望['version']:
            raise 已变更('写入',展示)
    elif 种类=='createIfAbsent' and 既有 is not None:
        raise 构造失败(尚未观察,f'尚未读取「{展示}」，不能覆盖既有文件')
    return 既有

def 写后版本(路径,展示):
    '发布之后的版本令牌。探测不到时交回 missing: 加路径，调用方仍能比较它是否变化'
    之后=探测状态(路径,展示)
    return f'missing:{路径}' if 之后 is None else 版本号(之后)

################################ 路径 ################################

def 展示路径(平台,机器工作目录,工作目录,路径):
    '''绝对展示拼写。

    Windows 的盘符相对基（C:Users）本身已经指向所在目录，再接进程目录会解析到别处，因此原样当作基；
    其余平台把相对基接到机器工作目录后面。
    POSIX 上带 .. 的拼写保留未归一形态，因为物理父目录遍历是调用方写的，错误消息要显示它本身
    '''
    盘符相对=平台=='win32' and 盘符相对基.match(工作目录) is not None
    绝对工作目录=工作目录 if os.path.isabs(工作目录) or 盘符相对 else 机器工作目录+os.sep+工作目录
    if os.path.isabs(路径):
        原始=路径
    else:
        原始=绝对工作目录+os.sep+路径
    归一=os.path.abspath(os.path.join(绝对工作目录,路径))
    if 平台=='win32':
        return 归一
    return 原始 if 上级分量.search(原始) is not None else 归一

def 本次工作目录(选项,默认工作目录):
    '本次调用的工作目录。调用方没给就用构造时的默认值'
    给定=选项['cwd'] if 选项 is not None and 'cwd' in 选项 else None
    if 给定 is not None:
        return 给定
    return 默认工作目录

def 解析目标(平台,机器工作目录,工作目录,路径):
    '''把请求路径解析成展示拼写与真实路径。

    缺失的目标也保持身份：真实路径解析到最后一段存在的祖先，缺失的分量原样留在后面，
    所以「新建一个还不存在的文件」与随后的写入拿到同一个身份。
    最近存在的祖先不是目录时整条路径不可能存在，当场报解析失败，不留给后面的元数据读取去猜
    '''
    if len(路径.strip())==0:
        raise 构造失败(路径不存在,'file_path 必须是非空字符串')
    展示=展示路径(平台,机器工作目录,工作目录,路径)
    try:
        真实=os.path.realpath(展示)
    except OSError as 错误:
        raise 分类错误('解析',展示,错误)
    if os.path.exists(真实):
        return {'display':展示,'real':真实}
    最近=真实
    while not os.path.exists(最近):#realpath 把缺失分量原样留下，所以自己走到最近存在的祖先
        上一级=os.path.dirname(最近)
        if 上一级==最近:
            return {'display':展示,'real':真实}
        最近=上一级
    if not os.path.isdir(最近):
        raise 构造失败(路径不存在,f'不能解析「{展示}」：上级路径不是目录')
    return {'display':展示,'real':真实}

################################ 行尾 ################################

def 规范行尾(文本):
    'CRLF 收成 LF。单独的 CR 不是行尾，原样保留'
    return 文本.replace('\r\n','\n')

def 判定CRLF(原始):
    '前 4096 个字符里 CRLF 对数是否多于单独的 LF。混排时按多数决定写回风格'
    样本=原始[:行尾采样字符数]
    crlf对数=样本.count('\r\n')
    return crlf对数>样本.count('\n')-crlf对数

def 恢复行尾(内容,crlf):
    'LF 内容按文件原来的行尾写回；文件本来用 LF 时原样返回'
    if not crlf:
        return 内容
    return 规范行尾(内容).replace('\n','\r\n')

################################ 解码 ################################

def 断言无NUL(字节,动词,展示):
    'NUL 字节说明内容是二进制而不是文本'
    if 0 in bytes(字节):
        raise 构造失败(不是文本,f'不能{动词}「{展示}」：这是二进制文件')

def 解码utf8(字节,动词,展示):
    '整段严格 UTF-8 解码。非法字节变成 FS_NOT_TEXT，不留下替换字符'
    try:
        return bytes(字节).decode('utf-8')
    except UnicodeDecodeError as 错误:
        raise 构造失败(不是文本,f'不能{动词}「{展示}」：不是合法的 UTF-8 文本',错误)

def 序列长度(引导字节):
    '''一个引导字节开启的 UTF-8 序列长度。

    0xC2 到 0xDF 开两字节，0xE0 到 0xEF 开三字节，0xF0 到 0xF4 开四字节，其余字节不开任何序列
    '''
    if 0xC2<=引导字节<=0xDF:
        return 2
    if 0xE0<=引导字节<=0xEF:
        return 3
    if 0xF0<=引导字节<=0xF4:
        return 4
    return 0

def 未完成序列(字节):
    '这段字节是否一个合法但还没写完的 UTF-8 序列的开头，因而可以带到下一步'
    期望=序列长度(字节[0])
    if 期望==0 or len(字节)>=期望:
        return False
    for 序号 in range(1,len(字节)):
        if 字节[序号]&0xC0!=0x80:
            return False
    return True

def 解码(字节,动词,展示):
    '一次读取的文本解码。读只看开头采样里有没有 NUL；改写整文件的变更拒绝任何 NUL'
    数据=bytes(字节)
    断言无NUL(数据[:采样字节数] if 动词=='读取' else 数据,动词,展示)
    return 解码utf8(数据,动词,展示)

################################ 读取准备 ################################

def 读取字节流(路径,展示,动词):
    '整文件读成字节。打开与读取失败按 errno 分类，缺失报 FS_NOT_FOUND'
    try:
        with open(路径,'rb') as 文件:
            return 文件.read()
    except OSError as 错误:
        raise 分类错误(动词,展示,错误)

def 为编辑读取(路径,展示):
    '为字面量编辑或补丁读取：任何 NUL 都拒绝，交出 LF 规范化正文与文件原有行尾'
    原始=解码(读取字节流(路径,展示,'编辑'),'编辑',展示)
    return {'content':规范行尾(原始),'crlf':判定CRLF(原始)}

def 读取差异基准(路径,最大字节):
    '''尽力取得的 LF diff 基准。

    非普通文件、达到上限、二进制、非 UTF-8、大小在读取期间变化或读不到，都只交出空基准：
    基准是可选的上下文，已提交的变更不该为它失败
    '''
    try:
        with open(路径,'rb') as 文件:
            信息=os.fstat(文件.fileno())#用打开后的句柄，避免 stat 与读之间文件被换掉
            if not stat.S_ISREG(信息.st_mode) or 信息.st_size>=最大字节:
                return None
            基准=文件.read(信息.st_size+1)
    except OSError:
        return None
    if len(基准)!=信息.st_size:#读到的大小与打开时的元数据不符，说明文件正在被改
        return None
    try:
        return 规范行尾(解码utf8(基准,'编辑',路径))
    except 文件操作错误:
        return None

def 应用字面量编辑(内容,编辑,展示):
    '对 LF 正文做字面量替换。空查找串、找不到、多义匹配各给对应码，否则按全部替换或首个替换'
    旧串=规范行尾(编辑['oldString'])#查找串也规范成 LF，才能和已规范化的正文对上
    if len(旧串)==0:
        raise 构造失败(编辑未找到,'old_string 必须是非空字符串')
    新串=规范行尾(编辑['newString'])#替换串同样规范成 LF，写回时再按文件原行尾恢复
    次数=内容.count(旧串)
    if 次数==0:
        raise 构造失败(编辑未找到,f'在「{展示}」里找不到 old_string')
    if not 编辑['replaceAll'] and 次数>1:
        raise 构造失败(编辑不唯一,f'old_string 在「{展示}」里匹配了 {次数} 处；请写得更具体，或把 replace_all 设为 true')
    return 内容.replace(旧串,新串) if 编辑['replaceAll'] else 内容.replace(旧串,新串,1)

################################ 查询操作 ################################

def 解析操作(请求,环境):
    '解析一个请求路径，交出展示拼写与真实路径'
    工作目录=本次工作目录(请求,环境.工作目录)
    return 解析目标(环境.平台,环境.工作目录,工作目录,请求['path'])

def 状态操作(请求,环境):
    '跟随链接的元数据；目标不存在时为空。跟随之后类型不会是 symlink'
    信息=探测状态(请求['path'],请求['path'])
    return None if 信息 is None else 描述信息(信息)

def 链接状态操作(请求,环境):
    '不跟随末段链接的元数据；末段是链接时类型为 symlink，目标是文件时大小可读'
    路径=请求['path']
    if len(路径.strip())==0:
        raise 构造失败(路径不存在,'file_path 必须是非空字符串')
    工作目录=本次工作目录(请求,环境.工作目录)
    展示=展示路径(环境.平台,环境.工作目录,工作目录,路径)
    信息=探测状态(展示,展示,False)
    return None if 信息 is None else 描述信息(信息)

def 列举操作(请求,环境):
    '''按名称列举目录的直接子项。

    每项带名称、展示路径、真实路径与元数据；不可解析或不可读取的子项让整次列举失败，
    因为结果里的每一项都会被调用方当成可继续操作的目标。容量按已装进结果的条目累计，
    超出的列举整体失败，而不是交出截断的目录
    '''
    路径=请求['path']
    展示=请求['display']
    信息=探测状态(路径,展示)
    if 信息 is None:
        raise 构造失败(路径不存在,f'不能列举「{展示}」：不存在')
    if not stat.S_ISDIR(信息.st_mode):
        raise 构造失败(不是目录,f'不能列举「{展示}」：不是目录')
    try:
        名称表=sorted(os.listdir(路径))
    except OSError as 错误:
        raise 分类错误('列举',展示,错误)
    条目表=[]
    已用码元=0
    for 名称 in 名称表:
        子目标=解析目标(环境.平台,路径,路径,名称)
        子状态=探测状态(子目标['real'],子目标['display'])
        条目={
            'name':名称,
            'display':展示路径(环境.平台,路径,展示,名称),
            'real':子目标['real'],
            'info':None if 子状态 is None else 描述信息(子状态),
        }
        已用码元+=码元数(条目['name'])+码元数(条目['display'])+码元数(条目['real'])+条目开销码元
        if not 可容纳(已用码元,环境.限制):
            raise 超出承载('列举',展示)
        条目表.append(条目)
    return 条目表

################################ 读取操作 ################################

def 读取普通文件状态(路径,展示):
    '跟随链接的元数据，并要求是普通文件。缺失报 FS_NOT_FOUND，与其他读取一致'
    try:
        信息=os.stat(路径)
    except OSError as 错误:
        raise 分类错误('读取',展示,错误)
    if not stat.S_ISREG(信息.st_mode):
        raise 构造失败(不是普通文件,f'不能读取「{展示}」：不是普通文件')
    return 信息

def 读取操作(请求,环境):
    '整文件文本。先看大小是否装得进连接，再解码'
    路径=请求['path']
    展示=请求['display']
    信息=读取普通文件状态(路径,展示)
    if not 可容纳(信息.st_size,环境.限制):
        raise 超出承载('读取',展示)
    return 解码(读取字节流(路径,展示,'读取'),'读取',展示)

def 步进读取操作(请求,环境):
    '''流式读取的一步：与整文件读取相同的 NUL 采样与 UTF-8 规则。

    一步可能在字符中间结束，只有合法但还没写完的序列才带到下一步，
    因此没有边界能解释的字节仍按非法 UTF-8 报告。
    字节序标记只在流的首步丢掉，与整文件读取一致；后续步进里出现的标记是正文
    '''
    数据=bytes(请求['bytes'])
    已有=bytes(请求['tail'])
    偏移=请求['offset']
    展示=请求['display']
    采样=max(0,min(len(数据),采样字节数-偏移))
    断言无NUL(数据[:采样],'读取',展示)
    合并=已有+数据
    首步=偏移-len(已有)<=0
    可截断=0 if 请求['final'] else min(3,len(合并))
    for 截断 in range(0,可截断+1):
        余下=合并[len(合并)-截断:] if 截断>0 else b''
        if 截断>0 and not 未完成序列(余下):
            continue
        try:
            文本=合并[:len(合并)-截断].decode('utf-8-sig' if 首步 else 'utf-8')
        except UnicodeDecodeError:
            continue
        return {'text':文本,'tail':余下}
    raise 构造失败(不是文本,f'不能读取「{展示}」：不是合法的 UTF-8 文本')

def 读取字节操作(请求,环境):
    '''按上限读取原始字节。

    先按大小拒绝，读取时再多读一字节，因此上限检查之后文件长大也能被发现，而不是交出截断内容
    '''
    路径=请求['path']
    展示=请求['display']
    最大字节=请求['maxBytes']
    信息=读取普通文件状态(路径,展示)
    if 信息.st_size>最大字节:
        raise 构造失败(文件过大,f'不能读取「{展示}」：{信息.st_size} 字节，超过 {最大字节} 字节上限')
    分块表=[]
    已读字节=0
    try:
        with open(路径,'rb') as 文件:
            while 已读字节<=最大字节:
                分块=文件.read(min(64*1024,最大字节+1-已读字节))#多读这一字节，检查之后文件长大也能发现
                if len(分块)==0:
                    break
                分块表.append(分块)
                已读字节+=len(分块)
    except OSError as 错误:
        raise 分类错误('读取',展示,错误)
    if 已读字节>最大字节:
        raise 构造失败(文件过大,f'不能读取「{展示}」：内容超过 {最大字节} 字节上限')
    return b''.join(分块表)
