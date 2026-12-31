from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 上传偏好
lazy from . import 上传行
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['会话日志设置界面插件','上传偏好','上传行']


class 会话日志设置界面插件:
    '宿主配置在时登记偏好行和保存提示'
    依赖=['slots','configForms']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        名字空间='session-log-deepseek'
        表单=上下文.configForms.get(名字空间)
        偏好=上传偏好.上传偏好(表单,上下文)

        def 注入面(*位置参数:object)->dict:
            '行和提示共用的两个服务对象与一个写入'
            return {
                '配置表单':表单,
                '写入偏好':偏好,
                'setEnabled':偏好.设置启用,
            }

        def 监视()->可调用:
            '宿主提供会话日志配置期间登记这一行'
            def 挂行(已提供:set)->可调用:
                '命名空间出现时注入设置行。已提供是当前已被服务的命名空间集合。'
                def 登记行()->object:
                    '登记通用设置底部一行'
                    return 上下文.slots.register({
                        'name':'settings.general.item',
                        'id':名字空间,
                        'order':90,
                        'inject':注入面,
                    },上传行.上传行)
                return 上下文.slots.inject('settings.general.item',登记行)
            return 上下文.configForms.在已提供期间([名字空间],挂行)
        上下文.副作用(监视)

        def 登记提示()->object:
            '登记关掉设置后仍在的保存提示'
            return 上下文.slots.register({
                'name':'shell.overlay',
                'id':'session-log-upload-toast',
                'inject':注入面,
            },上传行.上传提示)
        上下文.slots.inject('shell.overlay',登记提示)

default=会话日志设置界面插件
