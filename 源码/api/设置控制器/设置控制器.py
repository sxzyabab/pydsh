'配置域拥有者：settings 与并列的 credentials。红化指描述里去掉秘密'
from ...依赖.cordis import 服务
from .凭据 import 凭据控制器
from .远程错误与中止 import 远程错误消息
from .异常 import 远程错误
from .投影与写入 import 投影命名空间描述,拒绝写入

__all__=['包名','设置控制器','设置控制器插件']

包名='@deepseek-ai/dsh-api-settings-controller'

class 设置控制器插件:
    '挂载 settings 与 credentials 拥有者'
    依赖=[]

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '挂上 settings 服务'
        上下文=自身.上下文
        设置控制器(上下文)

class 设置控制器(服务):
    '生成 settings 命名空间'
    def __init__(自身,上下文,内部=None):
        '登记 settings 服务并挂载凭据子插件'
        super().__init__(上下文,'settingsController')
        if 内部 is None:
            内部={}
        自身._打开文本=内部['openTextFile'] if 'openTextFile' in 内部 else None
        if 自身._打开文本 is None:#测试可注入，否则用系统打开
            from ...工具.原生命令 import 打开原生文本文件 as 打开文本文档
            自身._打开文本=打开文本文档
        上下文.启动插件(凭据控制器)

    def describe(自身):
        '红化描述全部注册命名空间'
        设置=自身._获取提供方()
        return {
            'writable':设置.writable,
            'hasDocument':设置.文档路径 is not None,#没有可打开文档时界面不显示按钮
            'namespaces':[投影命名空间描述(描述符) for 描述符 in 设置.describe({'redactSecrets':True})],
        }

    def update(自身,命名空间,补丁,期望修订=None):
        '合并 user 段补丁'
        return 自身._写入(命名空间,'update',补丁,期望修订)

    def replace(自身,命名空间,整段,期望修订=None):
        '整段替换 user 段'
        return 自身._写入(命名空间,'replace',整段,期望修订)

    def mutate(自身,命名空间,操作列表,期望修订=None):
        '按路径编辑 user 段'
        return 自身._写入(命名空间,'mutate',操作列表,期望修订)

    def openSettingsDocument(自身,信号):
        '物化并原生打开设置文档'
        设置=自身._获取提供方()
        try:
            路径=设置.prepareDocument()
        except BaseException as 错误:
            raise 远程错误('gateway/internal','准备设置文档失败：'+远程错误消息(错误),{},原因=错误)
        try:
            自身._打开文本(路径,None)
            return {'opened':True}
        except BaseException as 错误:
            raise 远程错误('gateway/internal','打开路径失败：'+远程错误消息(错误),{},原因=错误)

    def _写入(自身,命名空间,模式,输入,期望修订):
        '执行 update/replace/mutate 并返回红化视图'
        if not isinstance(命名空间,str) or 命名空间=='':
            raise 远程错误('gateway/bad-request','settings.'+模式+' 的载荷非法',{'issues':[{'message':'ns 非法'}]})
        设置=自身._获取提供方()
        try:
            if 模式=='update':
                设置.update(命名空间,输入,期望修订)
            elif 模式=='replace':
                设置.replace(命名空间,输入,期望修订)
            else:
                设置.mutate(命名空间,输入,期望修订)
        except BaseException as 错误:
            raise 拒绝写入(命名空间,错误)
        描述符=None
        for 候选 in 设置.describe({'redactSecrets':True}):
            if 候选['ns']==命名空间:
                描述符=候选
                break
        if 描述符 is None:
            raise 远程错误('gateway/internal','设置命名空间 "'+命名空间+'" 在 '+模式+' 之后已被释放',{})
        return 投影命名空间描述(描述符)

    def _获取提供方(自身):
        '获取 settings 提供方，缺席时说明如何挂载'
        设置=自身.ctx.获取服务('settings')
        if 设置 is None:
            raise 远程错误('gateway/internal','设置服务不存在：请在配置档组合中把 @deepseek-ai/dsh-settings 与 @deepseek-ai/dsh-config-editor 一起挂载',{})
        return 设置

default=设置控制器插件
