'会话头的校验与脱离：格式版本、id、创建时间、工作目录、父会话与委托深度都在这里核一次'
from dataclasses import dataclass as 数据类
from ....基础设施.通用工具 import 当前毫秒
from ....工具.值 import 是否安全整数
from ....工具.值 import 快照json值
from ..事件.类型 import 会话格式版本
from ..异常 import 会话错误

__all__=['是否绝对路径','校验会话头','快照会话头']

@数据类(frozen=True)
class 会话头记录:
    '耐久会话头。可选字段缺席时组回的字典不含对应键'
    版本:object
    标识:object
    创建于:object
    已播种:object
    工作目录:object=None
    带工作目录:bool=False
    父会话:object=None
    带父会话:bool=False
    来源:object=None
    带来源:bool=False
    委托深度:object=None
    带委托深度:bool=False
    预设:object=None
    带预设:bool=False

    def 组字典(自身):
        '写进会话前按原键组回。缺席的可选字段不写'
        结果={
            'version':自身.版本,
            'id':自身.标识,
            'createdAt':自身.创建于,
            'isSeeded':自身.已播种,
        }
        if 自身.带工作目录:
            结果['cwd']=自身.工作目录
        if 自身.带父会话:
            结果['parentSession']=自身.父会话
        if 自身.带来源:
            结果['origin']=自身.来源
        if 自身.带委托深度:
            结果['delegationDepth']=自身.委托深度
        if 自身.带预设:
            结果['agentPreset']=自身.预设
        return 结果

def 是否绝对路径(路径):
    '对齐 Node path.isAbsolute：POSIX 与 Windows 两种形态都认，与宿主平台无关'
    if not isinstance(路径,str) or 路径=='':
        return False
    if 路径[0] in '/\\':
        return True
    是盘符=len(路径)>2 and 路径[1]==':' and 路径[0].isascii() and 路径[0].isalpha()
    return 是盘符 and 路径[2] in '/\\'


def 校验会话头(标识,输入):
    '就地校验一份会话头。字段名与上游耐久头一致'
    # 版本、id 和创建时间必须先对上
    if type(输入) is not dict:
        raise 会话错误('会话头不是普通 JSON 记录')
    if 输入.get('version')!=会话格式版本:
        raise 会话错误(f'会话头 version 必须是 {会话格式版本}，实际为 {输入.get("version")}')
    if 输入.get('id')!=标识:
        raise 会话错误(f'会话头 id "{输入.get("id")}" 与会话 id "{标识}" 不一致')
    创建于=输入.get('createdAt')
    if not 是否安全整数(创建于) or 创建于<0:
        raise 会话错误('会话头 createdAt 必须是非负安全整数')
    # 可选字段只接受约定形态；seedLength 已经不能再出现
    if 'cwd' in 输入:
        工作目录=输入['cwd']
        if not isinstance(工作目录,str):
            raise 会话错误('会话头 cwd 必须是字符串')
        if not 是否绝对路径(工作目录):
            raise 会话错误(f'会话头 cwd 必须是绝对路径，实际为 "{工作目录}"')
    if 'parentSession' in 输入 and not isinstance(输入['parentSession'],str):
        raise 会话错误('会话头 parentSession 必须是字符串')
    if 'seedLength' in 输入:
        raise 会话错误('会话头含非法字段 "seedLength"')
    if not isinstance(输入.get('isSeeded'),bool):
        raise 会话错误('会话头 isSeeded 必须是布尔')
    if 'origin' in 输入 and 输入['origin']!='subagent':
        raise 会话错误('会话头 origin 必须是 "subagent"')
    if 'delegationDepth' in 输入:
        深度=输入['delegationDepth']
        if not 是否安全整数(深度) or 深度<0:
            raise 会话错误('会话头 delegationDepth 必须是非负安全整数')
    if 'agentPreset' in 输入 and not isinstance(输入['agentPreset'],str):
        raise 会话错误('会话头 agentPreset 必须是字符串')
    return 输入


def 快照会话头(标识,来源=None):
    '脱离、校验并冻结会话发表的创建元数据'
    if 来源 is None:
        输入=会话头记录(会话格式版本,标识,当前毫秒(),False).组字典()
    else:
        输入=来源
    try:
        快照=快照json值(输入)
    except ValueError:
        raise 会话错误('会话头无法无损 JSON 序列化') from None
    return 校验会话头(标识,快照)
