'JSONL 会话持久化后端的磁盘格式辅助'
from __future__ import annotations
lazy import json,os,re
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....内核.会话 import 会话格式版本,已知会话事件类型
lazy from ...会话格式 import 会话格式不支持迁移错误
lazy from ...会话格式 import 会话格式文件名工具
lazy from ...会话格式目录 import 会话格式目录
lazy from ...会话格式 import 会话格式编解码工具
lazy from ...会话格式 import 已发布v4产物校验
lazy from ...会话持久化 import 会话格式不支持错误
lazy from ..异常 import 会话文件错误
lazy from dataclasses import dataclass as 数据类

__all__=[
    '默认压缩','产物路径工具','物理头工具','事件行工具','日志扫描结果','日志扫描工具',
]

默认压缩='zstd'
头必填=('type','version','id','createdAt','isSeeded','delegationDepth')#头行必填键
头可选=('cwd','parentSession','origin','agentPreset')#头行可选键
头键=frozenset([*头必填,*头可选])#头行全部合法键
安全码元=re.compile(r'^[A-Za-z0-9._-]\Z',re.ASCII)#路径安全码元
首行消息='会话日志损坏：首行不是会话头'


class 产物路径工具:
    '会话产物在配置根下的命名与目录布局'

    @staticmethod
    def 压缩后缀(压缩:str)->str:
        'zstd 为 `.zstd`，明文为空'
        return '.zstd' if 压缩=='zstd' else ''

    @staticmethod
    def 代次日志文件名(版本:int,压缩:str)->str:
        '返回一代不可变会话格式的规范文件名'
        return 会话格式文件名工具.会话格式日志文件名(版本)+产物路径工具.压缩后缀(压缩)

    @staticmethod
    def 解析代次日志文件名(文件名:str,压缩:str)->int|None:
        '按所选物理编码解析一代规范文件名；不是规范名就返回 None'
        后缀=产物路径工具.压缩后缀(压缩)
        if not 文件名.endswith(后缀):
            return None
        return 会话格式文件名工具.解析会话格式日志文件名(文件名[:len(文件名)-len(后缀)])

    @staticmethod
    def 编码路径分量(原始:str)->str:
        '把任意字符串编码为单个安全路径分量'
        if len(原始)==0:
            raise 会话文件错误('路径段不能为空')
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

    @staticmethod
    def 项目键(工作目录:str)->str:
        '为项目路径构造可读目录键'
        if len(工作目录)==0:
            raise 会话文件错误('项目路径不能为空')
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

    @staticmethod
    def 项目目录(根:str,工作目录:str|None=None)->str:
        '配置根下人类可导航的项目目录'
        if 工作目录 is None:
            return os.path.join(根,'_no-cwd')
        return os.path.join(根,产物路径工具.项目键(工作目录))

    @staticmethod
    def 会话目录(根:str,工作目录:str|None,标识:object)->str:
        '单会话拥有的目录'
        return os.path.join(产物路径工具.项目目录(根,工作目录),产物路径工具.编码路径分量(str(标识)))

    @staticmethod
    def 日志路径(根:str,会话头:dict,压缩:str|None=None)->str:
        '构造会话当前代次的追加目标路径'
        if 压缩 is None:
            压缩=默认压缩
        目录=产物路径工具.会话目录(根,会话头.get('cwd'),会话头['id'])
        return os.path.join(目录,产物路径工具.代次日志文件名(会话格式版本,压缩))


class 物理头工具:
    '物理头行的编解码与形态校验。头行是落盘线协议，进出都是驼峰键字典'

    @staticmethod
    def 编码头行(会话头:dict,继承事件数:int|None=None)->dict:
        '从逻辑会话头编码出物理头行字典，可选字段缺席就不写键'
        if 会话头.get('isSeeded') and 继承事件数 is None:
            raise 会话文件错误('已播种的会话头必须带继承事件计数')
        切点=0 if 继承事件数 is None else 继承事件数
        if not 会话头.get('isSeeded') and 切点!=0:
            raise 会话文件错误('未播种的会话头继承事件计数必须是 0')
        return 会话格式目录.编码当代头({
            **会话头,
            'delegationDepth':会话头['delegationDepth'] if 'delegationDepth' in 会话头 else 0,#委托深度缺省为0
        },切点)

    @staticmethod
    def 断言无已退役字段(头值:object):
        '拒绝永不出现在已发布会话头中的策略字段'
        if not isinstance(头值,dict):
            return
        if 'sandboxMode' in 头值 or 'approvalPolicy' in 头值:
            raise 会话文件错误('会话头使用了已退役的策略基线字段')

    @staticmethod
    def 拒绝外来版本(头值:dict):
        '拒绝本构建不读取的格式版本'
        版本=头值['version'] if 'version' in 头值 else None
        if not isinstance(版本,(int,float)) or isinstance(版本,bool) or 版本==会话格式版本:
            return
        标识=头值['id'] if 'id' in 头值 else None
        标识文本=标识 if isinstance(标识,str) else str(标识)
        raise 会话格式不支持错误(
            f'会话 {标识文本!r} 的存盘格式是 v{版本}，本构建只支持 v{会话格式版本}',
        )

    @staticmethod
    def 是头行(头值:object)->bool:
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
        if 头值['type']!='session':
            return False

        #版本允许小数，创建时刻与委托深度必须是非负整数
        版本=头值['version']
        if not isinstance(版本,(int,float)) or isinstance(版本,bool):
            return False
        创建=头值['createdAt']
        if not isinstance(创建,int) or isinstance(创建,bool) or 创建<0:
            return False
        深度=头值['delegationDepth']
        if not isinstance(深度,int) or isinstance(深度,bool) or 深度<0:
            return False
        if not isinstance(头值['id'],str):
            return False
        if not isinstance(头值['isSeeded'],bool):
            return False

        #可选字段各自有自己的类型；cwd 还必须是绝对路径，其余三项允许显式 null
        if 'cwd' in 头值 and (not isinstance(头值['cwd'],str) or not os.path.isabs(头值['cwd'])):
            return False
        父会话=头值['parentSession'] if 'parentSession' in 头值 else None
        if 父会话 is not None and not isinstance(父会话,str):
            return False
        来源=头值['origin'] if 'origin' in 头值 else None
        if 来源 is not None and 来源!='subagent':
            return False
        预设=头值['agentPreset'] if 'agentPreset' in 头值 else None
        if 预设 is not None and not isinstance(预设,str):
            return False
        return True

    @staticmethod
    def 头行转元数据(行:dict)->dict:
        '把一条当前物理头译成逻辑元数据；缺席的可选键不出现在结果里'
        元={'version':会话格式版本,'id':行['id'],'createdAt':行['createdAt'],
            'isSeeded':行['isSeeded'],'delegationDepth':行['delegationDepth']}
        for 键名 in 头可选:
            if 键名 in 行:
                元[键名]=行[键名]
        return 元

    @staticmethod
    def 断言首帧(明文:bytes):
        '断言可独立解码的第一帧只含头记录'
        if len(明文)==0 or 明文.find(b'\n')!=len(明文)-1:
            raise 会话文件错误('Zstandard 会话日志损坏：首帧不是恰好一行头')


class 事件行工具:
    '事件批与 JSONL 文本的互转'

    @staticmethod
    def 编码批次(事件列表:list|tuple)->str:
        '把一批事件序列化为 JSONL 行（无尾随换行）'
        return '\n'.join(
            紧凑json编码(会话格式目录.编码当代事件(事件)) for 事件 in 事件列表)


@数据类(frozen=True)
class 日志扫描结果:
    '一次 JSONL 扫描保留下来的连续事件前缀'
    会话头:dict#逻辑会话头属于落盘线协议值
    继承事件数:int
    事件:tuple
    事件状态:str
    已提交字节:int


class 日志扫描工具:
    '把完整或撕裂的 JSONL 缓冲解析成保留的事件前缀'

    @staticmethod
    def 扫描(文本或字节:str|bytes,恢复:str='recoverable')->日志扫描结果:
        '解析一份日志缓冲；撕裂尾只保留已提交的完整行'
        if isinstance(文本或字节,str):
            缓冲=文本或字节.encode('utf-8')
        else:
            缓冲=文本或字节
        换行=缓冲.find(b'\n')
        if 换行<0:
            raise 会话文件错误('会话日志为空或缺少头')

        #先切开头行。头坏了整份日志都不能解释
        头记录=缓冲[:换行+1]
        其余=缓冲[换行+1:]
        try:
            头对象=json.loads(头记录[:-1].decode('utf-8'))
        except json.JSONDecodeError:
            raise 会话文件错误('会话日志损坏：头行不是合法 JSON')
        if not isinstance(头对象,dict):
            raise 会话文件错误('会话日志损坏：首行不是 JSON 对象')
        物理头工具.拒绝外来版本(头对象)
        物理头工具.断言无已退役字段(头对象)
        if not 物理头工具.是头行(头对象):
            raise 会话文件错误(首行消息)
        try:
            恢复器=会话格式目录.创建恢复(头对象,{'recovery':恢复,'validation':'transformed'})
        except (会话格式不支持迁移错误,会话格式不支持错误,TypeError,KeyError,ValueError,AttributeError):
            raise 会话文件错误(首行消息)
        元=物理头工具.头行转元数据(头对象)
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
                问题=会话文件错误(f'会话日志损坏：第 {行号} 行的已提交事件无法解析')
                if 恢复=='strict':
                    raise 问题
                if 延迟错误 is None:
                    延迟错误=问题
                continue
            try:#当前代结构准入必须先于可恢复尾抑制
                会话格式编解码工具.断言v4行准入(行对象,已知会话事件类型)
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
            except (TypeError,KeyError,ValueError,AttributeError) as 错误:
                问题=会话文件错误(f'会话日志损坏：第 {行号} 行的已提交事件非法: {错误}')
                if 恢复=='strict':
                    raise 问题
                延迟错误=问题
                if isinstance(行对象,dict) and 行对象.get('type')=='turn/end':
                    raise 问题
                continue
            提交字节=行末
        产物=恢复器.完成()
        已发布v4产物校验.断言关系(产物,已知会话事件类型)
        return 日志扫描结果(元,产物['inheritedEventCount'],tuple(产物['events']),'shared-frozen',提交字节)
