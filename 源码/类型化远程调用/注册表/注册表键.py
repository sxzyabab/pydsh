'注册表键的拼法、各类校验与共享小工具'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ..协议 import 远程标记工具
lazy from .异常 import 注册表错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '全局资源种类','查找保留','宿主保留',
    '拼模式键','注册表键工具',
]

全局资源种类='global'
查找保留=('parameter','wire','hostTypeSymbol','wireTypeSymbol')
宿主保留=('wire','wireTypeSymbol')


@数据类(frozen=True)
class 模式记录:
    '一条已物化的生成模式'
    名称:str
    模式:object
    包名:str
    面:str
    键:str


@数据类(frozen=True)
class 包记录:
    '一份已登记的包-面模型'
    包名:str
    面:str
    键:str
    模型:object

def 拼模式键(包名:str,名:str)->str:
    '拼出一条生成模式的全局键 `<package>#<name>`'
    return 包名+'#'+名

class 注册表键工具:
    '注册表键拼法、校验、过滤、物化与寿命挂接'
    @staticmethod
    def 拼包面键(包名:str,面:str)->str:
        '拼出一份包-面模型的身份 `<package>#<face>`'
        return 包名+'#'+面

    @staticmethod
    def 拼端点(描述符:dict)->str:
        '拼出本地与远程调用注册表使用的端点键 `<namespace>/<method>`'
        return 描述符['namespace']+'/'+描述符['method']

    @staticmethod
    def 拒绝(说明:str):
        '注册表拒绝时只抛本包异常'
        raise 注册表错误(说明)

    @staticmethod
    def 校验非空(主语:str,值:str):
        '空串则抛'
        if len(值)==0:
            注册表键工具.拒绝(f'类型化远程调用：{主语}不能为空')

    @staticmethod
    def 校验段(主语:str,值:str):
        '空或含 # 则抛。包名允许端点段之外的字符'
        if len(值)==0 or '#' in 值:
            注册表键工具.拒绝(f'类型化远程调用：{主语} "{值}" 不能为空，也不能包含 "#"')

    @staticmethod
    def 校验线路名(主语:str,值:object):
        '点段或非法字符则抛'
        if not 远程标记工具.是否合法远程段(值):
            注册表键工具.拒绝(f'类型化远程调用：{主语} "{值}" 只能包含端点段字符')

    @staticmethod
    def 校验编解码(编解码:dict,主语:str):
        '弱 JSON 模式直接通过。严格模式要有类型符号与 create'
        if 编解码.get('mode')=='src-json':
            return
        注册表键工具.校验非空(主语+'的类型符号',编解码.get('typeSymbol') or '')
        if not callable(编解码.get('create')):
            注册表键工具.拒绝(f'类型化远程调用：{主语}的严格编解码没有 create 工厂')

    @staticmethod
    def 匹配过滤(记录:object,过滤:object)->bool:
        '未指定包或面则放行。过滤是调用方给的字典，缺席键表示不筛'
        if type(过滤) is dict:
            if 'package' in 过滤 and 过滤['package'] is not None and 记录.包名!=过滤['package']:
                return False
            if 'face' in 过滤 and 过滤['face'] is not None and 记录.面!=过滤['face']:
                return False
        return True

    @staticmethod
    def 物化模式(记录:dict)->模式记录:
        '首次调用 create 并缓存活模式'
        模式=记录['value'] if 'value' in 记录 else None
        if 模式 is None:
            模式=记录['create']()
            记录['value']=模式
        return 模式记录(记录['name'],模式,记录['package'],记录['face'],记录['key'])

    @staticmethod
    def 挂寿命(上下文:上下文,标签:str,装上:可调用,拆掉:可调用):
        '装上之后把拆掉交给当前纤程。装上失败则不会留下拆掉'
        def 生命周期():
            装上()
            yield 拆掉
        return 上下文.副作用(生命周期,标签)

    @staticmethod
    def 套上覆盖(提供方:dict,覆盖:dict|None,保留键:tuple)->dict:
        '覆盖解析器只替换 resolve。resource 有值时留在视图上'
        if 覆盖 is None:
            return 提供方
        视图={键:提供方[键] for 键 in 保留键}
        视图['resolve']=覆盖['provider']['resolve']
        资源=提供方.get('resource')
        if 资源 is not None:
            视图['resource']=资源
        return 视图

    @staticmethod
    def 引用相同才删(表:dict,键:object,条目:object)->bool:
        '仍是本次登记的条目才删。返回是否删掉了'
        if 表.get(键) is not 条目:
            return False
        del 表[键]
        return True
