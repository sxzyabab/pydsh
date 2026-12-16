'JSONL 会话持久化后端的磁盘格式辅助'
import json,os,re
from ....基础设施.通用工具 import 紧凑json编码
from ....内核.会话 import 会话格式版本,已知会话事件类型
from ...会话格式 import 会话格式不支持迁移错误
from ...会话格式 import (
    会话格式日志文件名,
    解析会话格式日志文件名,
)
from ...会话格式目录 import 会话格式目录
from ...会话格式 import 断言v4行准入
from ...会话格式 import 断言已发布v4关系
from ...会话持久化 import 会话格式不支持错误
from ..异常 import 会话文件错误 as Error#会话文件字节不合格式

__all__=[
    '默认压缩','日志后缀','代次日志文件名','解析代次日志文件名',
    '断言无已退役头字段','头转头行','编码路径分量','项目键',
    '项目目录','会话目录','代次日志路径','日志路径',
    '事件行','事件行文本','扫描日志',
]

默认压缩='zstd'
头必填=('type','version','id','createdAt','isSeeded','delegationDepth')#头行必填键
头可选=('cwd','parentSession','origin','agentPreset')#头行可选键
头键=frozenset([*头必填,*头可选])#头行全部合法键
安全码元=re.compile(r'^[A-Za-z0-9._-]\Z',re.ASCII)#路径安全码元

def 压缩后缀(压缩):
    'zstd 为 `.zstd`，明文为空'
    return '.zstd' if 压缩=='zstd' else ''

def 日志后缀(压缩):
    '返回一种物理编码对应的产物后缀'
    return '.jsonl'+压缩后缀(压缩)

def 代次日志文件名(版本,压缩):
    '返回一代不可变会话格式的规范文件名'
    return 会话格式日志文件名(版本)+压缩后缀(压缩)

def 解析代次日志文件名(文件名,压缩):
    '按所选物理编码解析一代规范文件名'
    后缀=压缩后缀(压缩)
    if not 文件名.endswith(后缀):
        return None
    return 解析会话格式日志文件名(文件名[:len(文件名)-len(后缀)])

def 断言无已退役头字段(头值):
    '拒绝永不出现在已发布会话头中的策略字段'
    if not isinstance(头值,dict):
        return
    if 'sandboxMode' in 头值 or 'approvalPolicy' in 头值:
        raise Error('会话头使用了已退役的策略基线字段')

def 头转头行(会话头,继承事件数=None):
    '从会话头构造头行对象'
    if 会话头.get('isSeeded') and 继承事件数 is None:
        raise Error('已播种的会话头必须带继承事件计数')
    切点=0 if 继承事件数 is None else 继承事件数
    if not 会话头.get('isSeeded') and 切点!=0:
        raise Error('未播种的会话头继承事件计数必须是 0')
    return 会话格式目录.编码当代头({
        **会话头,
        'delegationDepth':会话头['delegationDepth'] if 'delegationDepth' in 会话头 else 0,#委托深度缺省为0
    },切点)

def 是否头行(头值):
    '类型守卫：解析后的首行是形态完备的会话头'
    if not isinstance(头值,dict):
        return False

    #必填键齐全，且不能多出头行不认识的键
    for 键名 in 头必填:
        if 键名 not in 头值:
            return False
    for 键名 in 头值.keys():
        if 键名 not in 头键:
            return False
    if 头值.get('type')!='session':
        return False
    if not isinstance(头值.get('version'),(int,float)) or isinstance(头值.get('version'),bool):
        return False
    if not isinstance(头值.get('id'),str):
        return False

    #创建时刻和委托深度必须是非负整数
    创建=头值.get('createdAt')
    if not isinstance(创建,int) or isinstance(创建,bool) or 创建<0:
        return False
    深度=头值.get('delegationDepth')
    if not isinstance(深度,int) or isinstance(深度,bool) or 深度<0:
        return False

    #可选字段各自有自己的类型；cwd 还必须是绝对路径
    工作目录值=头值['cwd'] if 'cwd' in 头值 else None
    if 'cwd' in 头值 and (not isinstance(工作目录值,str) or not os.path.isabs(工作目录值)):
        return False
    父=头值.get('parentSession')
    if 父 is not None and not isinstance(父,str):
        return False
    if not isinstance(头值.get('isSeeded'),bool):
        return False
    来源=头值.get('origin')
    if 来源 is not None and 来源!='subagent':
        return False
    预设=头值.get('agentPreset')
    if 预设 is not None and not isinstance(预设,str):
        return False
    return True

def 编码路径分量(原始):
    '把任意字符串编码为单个安全路径分量'
    if len(原始)==0:
        raise Error('路径段不能为空')
    if 原始=='.':
        return '~002E'
    if 原始=='..':
        return '~002E~002E'
    输出=''
    for 码元 in 原始:
        if 码元!='~' and 安全码元.match(码元):
            输出+=码元
        else:
            输出+='~'+format(ord(码元),'04X')#波浪号加四位十六进制
    return 输出

def 项目键(工作目录):
    '为项目路径构造可读目录键'
    if len(工作目录)==0:
        raise Error('项目路径不能为空')
    可读=''
    分隔连续=False
    for 码元 in 工作目录:
        if 码元 in ('/','\\',':'):
            if not 分隔连续:#连续段只写一个-
                可读+='-'
            分隔连续=True
        elif 码元!='~' and 安全码元.match(码元):
            可读+=码元
            分隔连续=False
        else:
            可读+='~'+format(ord(码元),'04X')
            分隔连续=False
    段=可读.lstrip('-') or 'root'#去掉前导连字符，空则用root
    return '--'+段[:251]+'--'#两侧双连字符并截断

def 项目目录(根,工作目录=None):
    '配置根下人类可导航的项目目录'
    if 工作目录 is None:
        return os.path.join(根,'_no-cwd')
    return os.path.join(根,项目键(工作目录))

def 会话目录(根,工作目录,标识):
    '单会话拥有的目录'
    return os.path.join(项目目录(根,工作目录),编码路径分量(str(标识)))

def 代次日志路径(根,工作目录,标识,版本,压缩):
    '构造一代不可变会话格式路径'
    return os.path.join(会话目录(根,工作目录,标识),代次日志文件名(版本,压缩))

def 日志路径(根,会话头,压缩=None):
    '构造会话当前代次的追加目标路径；亦接受仅含 id 的定位头'
    if 压缩 is None:
        压缩=默认压缩
    工作目录=会话头.get('cwd') if isinstance(会话头,dict) else None
    标识=会话头['id'] if isinstance(会话头,dict) else 会话头
    return 代次日志路径(根,工作目录,标识,会话格式版本,压缩)

def 事件行(事件):
    '把一条当代事件序列化为一条无尾随换行的 JSONL 记录'
    return 紧凑json编码(会话格式目录.编码当代事件(事件))

def 事件行文本(事件列表):
    '把一批事件序列化为 JSONL 行（无尾随换行）'
    return '\n'.join(事件行(事件) for 事件 in 事件列表)

def 拒绝外来格式版本(头对象):
    '拒绝本构建不读取的格式版本'
    版本=头对象.get('version') if isinstance(头对象,dict) else None
    标识=头对象.get('id') if isinstance(头对象,dict) else None
    if not isinstance(版本,(int,float)) or isinstance(版本,bool) or 版本==会话格式版本:#缺版本或本版本
        return
    标识文本=标识 if isinstance(标识,str) else str(标识)
    raise 会话格式不支持错误(
        f'会话 {标识文本!r} 的存盘格式是 v{版本}，本构建只支持 v{会话格式版本}',
    )

def 头行转元数据(行):
    '把一条当前物理头译成逻辑元数据'
    元={
        'version':会话格式版本,
        'id':行['id'],
        'createdAt':行['createdAt'],
        'isSeeded':行['isSeeded'],
        'delegationDepth':行['delegationDepth'],
    }
    if 'cwd' in 行:
        元['cwd']=行['cwd']
    if 'parentSession' in 行:
        元['parentSession']=行['parentSession']
    if 'origin' in 行:
        元['origin']=行['origin']
    if 'agentPreset' in 行:
        元['agentPreset']=行['agentPreset']
    return {'meta':元,'inheritedEventCount':0}#物理头不再携带切点，先置0

def 扫描日志(文本或字节,恢复='recoverable'):
    '把完整或撕裂的 JSONL 缓冲解析为保留的事件前缀'
    if isinstance(文本或字节,str):
        缓冲=文本或字节.encode('utf-8')
    else:
        缓冲=文本或字节
    换行=缓冲.find(b'\n')
    if 换行<0:
        raise Error('会话日志为空或缺少头')

    #先切开头行。头坏了整份日志都不能解释
    头记录=缓冲[:换行+1]
    其余=缓冲[换行+1:]
    try:
        头对象=json.loads(头记录[:-1].decode('utf-8'))
    except json.JSONDecodeError:
        raise Error('会话日志损坏：头行不是合法 JSON')
    if not isinstance(头对象,dict):
        raise Error('会话日志损坏：首行不是 JSON 对象')
    拒绝外来格式版本(头对象)
    断言无已退役头字段(头对象)
    if not 是否头行(头对象):
        raise Error('会话日志损坏：首行不是会话头')
    try:
        恢复器=会话格式目录.创建恢复(头对象,{'recovery':恢复,'validation':'transformed'})
    except (会话格式不支持迁移错误,会话格式不支持错误,TypeError,KeyError,ValueError,AttributeError):
        raise Error('会话日志损坏：首行不是会话头')
    元=头行转元数据(头对象)['meta']
    提交字节=len(头记录)
    行号=0
    延迟错误=None
    偏移=0

    #逐行提交。可恢复模式下先记下坏行，直到遇见回合结束再抛
    while 偏移<=len(其余):
        下一=其余.find(b'\n',偏移)
        if 下一<0:
            break
        行=其余[偏移:下一]
        偏移=下一+1
        行号+=1
        行末=len(头记录)+偏移
        try:
            行对象=json.loads(行.decode('utf-8'))
        except (json.JSONDecodeError,UnicodeDecodeError):
            问题=Error(f'会话日志损坏：第 {行号} 行的已提交事件无法解析')
            if 恢复=='strict':
                raise 问题
            if 延迟错误 is None:
                延迟错误=问题
            continue
        try:#当前代结构准入必须先于可恢复尾抑制
            断言v4行准入(行对象,已知会话事件类型)
        except 会话格式不支持迁移错误 as 错误:
            raise 会话格式不支持错误(str(错误))
        if 延迟错误 is not None:
            if isinstance(行对象,dict) and 行对象.get('type')=='turn/end':
                raise 延迟错误
            continue
        try:
            恢复器.解码行(行对象)
        except 会话格式不支持迁移错误 as 错误:
            raise 会话格式不支持错误(str(错误))
        except Error:
            raise
        except (TypeError,KeyError,ValueError,AttributeError) as 错误:
            问题=Error(f'会话日志损坏：第 {行号} 行的已提交事件非法: {错误}')
            if 恢复=='strict':
                raise 问题
            延迟错误=问题
            if isinstance(行对象,dict) and 行对象.get('type')=='turn/end':
                raise 问题
            continue
        提交字节=行末
    产物=恢复器.完成()
    断言已发布v4关系(产物,已知会话事件类型)
    事件列表=list(产物['events'])
    return {
        'meta':元,
        'inheritedEventCount':产物['inheritedEventCount'],
        'events':事件列表,
        'eventState':'shared-frozen',
        'committedBytes':提交字节,
    }
