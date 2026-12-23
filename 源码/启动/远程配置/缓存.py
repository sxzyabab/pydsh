'''版本化的单例缓存：经共享存储域服务持久化最近一次成功配置'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...存储.存储 import 存储错误
from ...存储.存储域 import 域声明,域表
from ...存储.存储域 import 域错误
from .协议 import 解析配置
from .异常 import 远程配置错误
if 仅类型检查:
    from ...存储.存储域 import 域设施
__all__=['域缓存']

表格名='snapshots'#域里唯一的表
记录键='current'#单例记录键

class 缓存记录模式:
    '快照记录的线格式：端点、取回时刻与整份已校验配置'
    def 校验数据(自身,数据:object)->dict:
        '不符 schema 时抛远程配置错误，由域层收成记录非法'
        if type(数据) is not dict:
            raise 远程配置错误('远程配置缓存记录必须是映射')
        端点=数据['endpoint'] if 'endpoint' in 数据 else None
        if type(端点) is not str:
            raise 远程配置错误('远程配置缓存记录的 endpoint 必须是字符串')
        取回时刻=数据['fetchedAt'] if 'fetchedAt' in 数据 else None
        if isinstance(取回时刻,bool) or not isinstance(取回时刻,int) or 取回时刻<0:
            raise 远程配置错误('远程配置缓存记录的 fetchedAt 必须是非负整数')
        配置=数据['configuration'] if 'configuration' in 数据 else None
        return {'endpoint':端点,'fetchedAt':取回时刻,'configuration':解析配置(配置)}

配置缓存域=域声明(
    名称='remote_config',#域名是线协议与介质路径的一部分，保持上游原文
    版本=1,#本地格式版本，与服务器的 schema_version 无关
    表声明项=((表格名,域表(缓存记录模式())),),
    布局='per-record',
    坏记录策略='backup-and-skip',
)

class 域缓存:
    '同一时间只持一个域句柄的缓存适配器。写失败先丢句柄，下次重开'
    def __init__(自身,设施:域设施):
        '设施是已挂载的存储域服务'
        自身._设施=设施
        自身._域=None

    def _打开(自身)->object:
        '首次访问时开域；域名同时只能有一个句柄'
        if 自身._域 is None:
            自身._域=自身._设施.open(配置缓存域)
        return 自身._域

    def 读取(自身)->dict|None:
        '启动时读一次已存快照；第一次成功保存之前为空'
        return 自身._打开()[表格名].get(记录键)

    def 保存(自身,记录:dict):
        '写一条快照。写失败就把句柄丢掉，交给下一次重新打开'
        域对象=自身._打开()
        try:
            域对象[表格名][记录键]=记录
        except (域错误,存储错误,OSError):
            自身.关闭()
            raise

    def 关闭(自身):
        '释放域。重复关闭是空操作'
        域对象=自身._域
        自身._域=None
        if 域对象 is not None:
            域对象.close()
