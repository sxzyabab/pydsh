'所有者分享管理的服务面。方法都交给同一份操作'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .....依赖.cordis import 服务
if 仅类型检查:
    from .....依赖.cordis import 上下文
__all__=['分享远程']

class 分享远程(服务):
    '先按 remote access 拒绝 share-viewer，所有者才进入'
    def __init__(自身,上下文:上下文,操作:object):
        '以 liveshareShares 登记'
        super().__init__(上下文,'liveshareShares')
        自身.操作=操作

    def 创建(自身,请求:dict)->object:
        '发布一条会话并记下分享'
        return 自身.操作.创建(请求)

    def 列表(自身)->object:
        '对齐标题和权威之后列出本机分享'
        return 自身.操作.列表()

    def 停止(自身,请求:dict)->object:
        '本地停下，并在中继可达时删掉那一行'
        return 自身.操作.停止(请求)

    def 更新权限(自身,请求:dict)->object:
        '改档位、分叉开关或寿命'
        return 自身.操作.更新权限(请求)

    def 设置能力(自身,请求:dict)->object:
        '换成这份分享开放的插件端点'
        return 自身.操作.设置能力(请求)

    def 能力(自身)->object:
        '插件当前提议的端点'
        return 自身.操作.能力()

    def 中继(自身)->object:
        '所有者保存的服务端地址'
        return 自身.操作.中继()

    def 设置中继(自身,请求:dict)->object:
        '之后的分享发布到这个地址。空值清掉保存的地址'
        return 自身.操作.设置中继(请求)

    def 身份(自身,请求:dict)->object:
        '报告这个地址上的所有者身份，不带凭据'
        return 自身.操作.身份(请求)

    def 审计(自身,请求:dict)->object:
        '读中继上这份分享的审计'
        return 自身.操作.审计(请求)

    def 测试中继(自身)->object:
        '匿名看生效地址答不答应'
        return 自身.操作.测试中继()

    def 测试发布(自身,请求:dict)->object:
        '用一次性注册看本机能不能发布'
        return 自身.操作.测试发布(请求)
