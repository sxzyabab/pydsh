'域数据形态：带 schema 校验、会发出变更事件的键值域'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..存储 import 存储后端键工具
lazy from . import 异常,规范,域,事件
lazy from .异常 import 域错误,域介质不支持错误,域已打开错误
lazy from .规范 import 域表,域声明,全局槽,校验函数模式
lazy from .域 import 域实现
if 仅类型检查:
    from ...依赖.cordis import 上下文

class 存储域配置(BaseModel):
    '默认后端与逐域路由。backend 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    backend:str=Field(min_length=1,description='默认后端名')
    routes:dict[str,str]=Field(default_factory=dict,description='域名到后端名的路由')

__all__=[
    '异常','规范','域','事件',
    '域错误','域表','域声明','全局槽','校验函数模式','域设施',
    '存储域配置','存储域插件',
]


class 域设施:
    '按路由打开已声明的域。每个域名同时只能打开一次'

    def __init__(自身,上下文:上下文,配置:存储域配置):
        '记下上下文、默认后端与逐域路由'
        自身._上下文=上下文
        自身._默认后端=配置.backend
        自身._路由=配置.routes
        自身._域={}
        自身._预留=set()

    def open(自身,声明:域声明)->域实现:
        '打开一个域。坏记录策略为 backup-and-skip 且单元能挪走文档时，跳过这条并继续'
        #同名先占预留，整次失败再放开，避免并发打开同一个域
        if 声明.名称 in 自身._预留:
            raise 域已打开错误(f"域 '{声明.名称}' 已经打开")
        自身._预留.add(声明.名称)
        try:
            if 声明.名称 in 自身._路由:
                后端名=自身._路由[声明.名称]
            else:
                后端名=自身._默认后端
            后端=自身._上下文.storage.backend.get(后端名)
            if 后端.kv is None:
                raise 域介质不支持错误(
                    f"路由到域 '{声明.名称}' 的后端 '{后端名}' 没有键值面",
                )
            单元=后端.kv.open(声明.描述符())
            try:
                #坏记录在允许挪走时跳过，否则整次打开失败
                快照=单元.全部读出()
                表记录={}
                能挪走=声明.坏记录策略=='backup-and-skip' and 单元.可备份记录
                for 表名,表声明 in 声明.表声明项:
                    记录={}
                    for 键,原始 in 快照.记录映射[表名].items():
                        try:
                            记录[键]=表声明.解析已存(声明.名称,表名,键,原始)
                        except 域错误 as 错误:
                            if not 能挪走:
                                raise
                            单元.备份记录(表名,键)
                            自身._上下文.日志.错误(
                                f"域 '{声明.名称}' 表 '{表名}' 记录 '{键}' 未通过 schema，已挪出可读集并当作缺席。原因: {错误.__cause__}",
                            )
                    表记录[表名]=记录
                if 声明.全局 is None:
                    全局值=None
                elif 快照.全局值 is None:
                    全局值=声明.全局.初始值
                else:
                    全局值=声明.全局.解析已存(声明.名称,快照.全局值)
                域名=声明.名称

                def 关闭钩子():
                    '把名字还给设施，允许重新打开'
                    自身._域.pop(域名,None)
                    自身._预留.discard(域名)

                域对象=域实现(自身._上下文,声明,单元,表记录,全局值,关闭钩子)
                自身._域[域名]=域对象
                return 域对象
            except Exception:
                单元.close()
                raise
        except Exception:
            自身._预留.discard(声明.名称)
            raise

    def closeAll(自身):
        '关闭还开着的全部域'
        for 域对象 in list(自身._域.values()):
            域对象.close()


class 存储域插件:
    '等路由到的后端就绪后，把域形态挂到存储枢纽'
    依赖=['storage']
    Config=存储域配置

    def __init__(自身,上下文:上下文,配置值:存储域配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按配置里出现的后端名等依赖，就绪后挂域形态并提供 storageDomain'
        上下文=自身.上下文
        配置=自身.配置值
        后端列表=list({配置.backend,*配置.routes.values()})
        后端服务=[存储后端键工具.存储后端服务键(名称) for 名称 in 后端列表]

        def 安装(域上下文:上下文):
            '后端都就绪后建设施，挂上存储枢纽并登记拆除'
            设施=域设施(域上下文,配置)

            def 挂载()->可调用:
                '挂域形态。拆除时先关还开着的域，再卸挂载'
                卸载=域上下文.storage.mount('domain',设施)

                def 拆除():
                    '排空在途写后卸下形态'
                    设施.closeAll()
                    卸载()

                return 拆除

            域上下文.副作用(挂载)
            域上下文.提供服务('storageDomain',设施)

        上下文.依赖启动(后端服务,安装)


default=存储域插件
