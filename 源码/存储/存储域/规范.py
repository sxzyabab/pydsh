'域声明。调用方交来的 dict 只在定义域里读一次，之后包内用对象'
from dataclasses import dataclass as 数据类
from ..存储 import 单元名正则,键值单元描述符
from .异常 import 域介质不支持错误,域记录非法错误
__all__=['定义域','域表','域声明','解析已存']

@数据类
class 域表:
    '一张表。schema 在写入介质和从介质读回时校验值'
    值模式:object

@数据类
class 全局槽:
    '全局单例。初始值在介质还没有写过时使用，并不立刻落盘'
    模式:object
    初始值:object

@数据类
class 域声明:
    '校验之后的域。表是表名到域表，全局没有声明时是 None'
    名称:str
    版本:int
    域表映射:dict
    布局:str=None
    兼容版本:tuple=None
    坏记录策略:str=None
    全局:object=None

    def 描述符(自身):
        '交给后端 open 的描述符'
        return 键值单元描述符(
            自身.名称,
            自身.版本,
            list(自身.域表映射),
            自身.全局 is not None,
            自身.布局,
            自身.兼容版本,
        )

def 定义域(声明):
    '声明不合法时立刻失败，不碰到介质。返回域声明，不再把这份 dict 传进打开流程'
    名称=声明['name']
    if 单元名正则.fullmatch(名称) is None:
        raise 域介质不支持错误(f"域名 '{名称}' 必须匹配 {单元名正则.pattern}")
    版本=声明['version']
    if isinstance(版本,bool) or not isinstance(版本,int) or 版本<0:
        raise 域介质不支持错误(f"域 '{名称}' 的版本必须是非负整数，实际为 {版本}")
    兼容版本=None
    if 'compatibleVersions' in 声明:
        兼容版本=tuple(声明['compatibleVersions'])
        for 项 in 兼容版本:
            if isinstance(项,bool) or not isinstance(项,int) or 项<0 or 项>=版本:
                raise 域介质不支持错误(
                    f"域 '{名称}' 的 compatibleVersions 必须是小于版本 {版本} 的非负整数，实际为 {项}",
                )
    布局=声明['layout'] if 'layout' in 声明 else None
    if 布局 is not None and 布局 not in ('single','per-record'):
        raise 域介质不支持错误(
            f"域 '{名称}' 的 layout 必须是 'single' 或 'per-record'，实际为 {布局}",
        )
    坏记录策略=声明['invalidRecords'] if 'invalidRecords' in 声明 else None
    if 坏记录策略 is not None and 坏记录策略!='backup-and-skip':
        raise 域介质不支持错误(
            f"域 '{名称}' 的 invalidRecords 只能是 'backup-and-skip'，实际为 {坏记录策略}",
        )
    表={}
    for 表名,表声明 in 声明['tables'].items():
        if 单元名正则.fullmatch(表名) is None:
            raise 域介质不支持错误(f"域 '{名称}' 的表名 '{表名}' 必须匹配 {单元名正则.pattern}")
        if isinstance(表声明,域表):
            表[表名]=表声明
        else:
            表[表名]=域表(表声明['valueSchema'])
    全局=None
    if 'global' in 声明 and 声明['global'] is not None:
        原全局=声明['global']
        #None 是从未写入。schema 若把 None 解析成功，存进去的 null 再打开会变回初始值
        try:
            模式=原全局['schema']
            if hasattr(模式,'parse'):
                模式.parse(None)
            elif hasattr(模式,'校验数据'):
                模式.校验数据(None)
            else:
                模式(None)
            接受空=True
        except Exception:
            接受空=False
        if 接受空:
            raise 域介质不支持错误(
                f"域 '{名称}' 的全局 schema 不能接受 null：null 表示介质从未写入，存进去的 null 无法和缺席区分",
            )
        全局=全局槽(原全局['schema'],原全局['initial'])
    return 域声明(名称,版本,表,布局,兼容版本,坏记录策略,全局)

def 解析已存(域名,表,键,模式,原始):
    '按这张表或全局槽的 schema 读一条已存值。失败变成 域记录非法错误'
    try:
        if hasattr(模式,'parse'):#zod 形态的模式自己提供 parse
            return 模式.parse(原始)
        if hasattr(模式,'校验数据'):#本仓库 schemastery 字段的校验入口
            return 模式.校验数据(原始)
        return 模式(原始)#其余校验函数直接调用
    except Exception as 错误:
        if 表=='':
            槽位='全局槽'
        else:
            槽位=f"表 '{表}' 的记录 '{键}'"
        raise 域记录非法错误(
            f"域 '{域名}' 的已存{槽位}不符合 schema",
        ) from 错误
