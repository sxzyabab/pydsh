'配置域拥有者：settings 与并列的 credentials。红化指描述里去掉秘密'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .凭据 import 凭据控制器
lazy from .远程错误与中止 import 远程错误消息工具
lazy from .异常 import 远程错误
lazy from .投影与写入 import 命名空间投影工具,拒绝写入
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...配置.配置 import 设置提供方

__all__=['包名','设置控制器','设置控制器插件']

包名='@deepseek-ai/dsh-api-settings-controller'

class 设置控制器插件:
    '挂载 settings 与 credentials 拥有者'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '挂上 settings 服务'
        上下文=自身.上下文
        设置控制器(上下文)

class 设置控制器(服务):
    '生成 settings 命名空间'
    def __init__(自身,上下文:上下文,内部:dict|None=None):
        '登记 settings 服务并挂载凭据子插件'
        super().__init__(上下文,'settingsController')
        if 内部 is None:
            内部={}
        自身._打开文本=内部['openTextFile'] if 'openTextFile' in 内部 else None
        if 自身._打开文本 is None:#测试可注入，否则用系统打开
            from ...工具.原生命令 import 路径打开工具
            自身._打开文本=路径打开工具.打开原生文本文件
        上下文.启动插件(凭据控制器)

    def 描述设置(自身)->dict:
        '红化描述全部注册命名空间'
        设置=自身._获取提供方()
        return {
            'writable':设置.可写,
            'hasDocument':设置.文档路径 is not None,#没有可打开文档时界面不显示按钮
            'namespaces':[命名空间投影工具.投影命名空间描述(描述符) for 描述符 in 设置.描述命名空间(True)],
        }

    def 合并设置(自身,命名空间:str,补丁:object,期望修订:int|None=None)->dict:
        '合并 user 段补丁'
        return 自身._写入(命名空间,'update',补丁,期望修订)

    def 替换设置(自身,命名空间:str,整段:object,期望修订:int|None=None)->dict:
        '整段替换 user 段'
        return 自身._写入(命名空间,'replace',整段,期望修订)

    def 按路径改设置(自身,命名空间:str,操作列表:list,期望修订:int|None=None)->dict:
        '按路径编辑 user 段'
        return 自身._写入(命名空间,'mutate',操作列表,期望修订)

    def 打开设置文档(自身,信号:object)->dict:
        '物化并原生打开设置文档'
        设置=自身._获取提供方()
        try:
            路径=设置.准备文档()
        except BaseException as 错误:
            raise 远程错误('gateway/internal','准备设置文档失败：'+远程错误消息工具.远程错误消息(错误),{},原因=错误)
        try:
            自身._打开文本(路径,None)
            return {'opened':True}
        except BaseException as 错误:
            raise 远程错误('gateway/internal','打开路径失败：'+远程错误消息工具.远程错误消息(错误),{},原因=错误)

    def _写入(自身,命名空间:str,模式:str,输入:object,期望修订:int|None)->dict:
        '执行 update/replace/mutate 并返回红化视图'
        if not isinstance(命名空间,str) or 命名空间=='':
            raise 远程错误('gateway/bad-request','settings.'+模式+' 的载荷非法',{'issues':[{'message':'ns 非法'}]})
        设置=自身._获取提供方()
        try:
            if 模式=='update':
                设置.合并用户节(命名空间,输入,期望修订)
            elif 模式=='replace':
                设置.替换用户节(命名空间,输入,期望修订)
            else:
                设置.按路径改写(命名空间,输入,期望修订)
        except BaseException as 错误:
            raise 拒绝写入(命名空间,错误)
        描述符=None
        for 候选 in 设置.描述命名空间(True):
            if 候选.命名空间==命名空间:
                描述符=候选
                break
        if 描述符 is None:
            raise 远程错误('gateway/internal','设置命名空间 "'+命名空间+'" 在 '+模式+' 之后已被释放',{})
        return 命名空间投影工具.投影命名空间描述(描述符)

    def _获取提供方(自身)->设置提供方:
        '获取 settings 提供方，缺席时说明如何挂载'
        设置=自身.ctx.获取服务('settings')
        if 设置 is None:
            raise 远程错误('gateway/internal','设置服务不存在：请在配置档组合中把 @deepseek-ai/dsh-settings 与 @deepseek-ai/dsh-config-editor 一起挂载',{})
        return 设置

default=设置控制器插件
