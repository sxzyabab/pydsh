'网页搜索设置页：摘要一行说明，其余视图画共享设置表单'
from __future__ import annotations
lazy from ..ui_基础界面组件 import 密钥字段,取值字段
lazy from ..ui_基础界面组件 import 插件设置页

__all__=['网页搜索设置']


class 网页搜索设置(插件设置页):
    '网页搜索提供方的设置页：密钥、接口地址、单次请求最多搜索次数'
    必需份额=('view','表单','edit','resetField','discard','save')

    def 摘要句(自身)->str:
        '摘要视图那一句说明'
        return '设置 DeepSeek 的搜索提供方。'

    def 声明字段(自身,状态:dict)->tuple:
        '表单视图里的三个字段。密钥、地址与次数各一份'
        已配=状态['apiKeyConfigured']

        def 改密钥(文:str):
            '把失焦后的密钥草稿交给暂存'
            自身.属性['edit']('apiKey',文)

        def 改地址(文:str):
            '把失焦后的接口地址交给暂存'
            自身.属性['edit']('baseURL',文)

        def 复地址()->str:
            '恢复接口地址默认，返回该写回输入框的文本'
            return 自身.属性['resetField']('baseURL')

        def 改次数(文:str):
            '把失焦后的搜索次数交给暂存'
            自身.属性['edit']('maxUses',文)

        def 复次数()->str:
            '恢复搜索次数默认，返回该写回输入框的文本'
            return 自身.属性['resetField']('maxUses')
        地址=状态['baseURL']
        次数=状态['maxUses']
        return (
            ('密钥',密钥字段,{
                '标识':'plugin-config-web-search-key',
                '标题':'API 密钥',
                '提示':'不写入设置文件。留空表示保持当前密钥。',
                '禁用':not 状态['apiKeyWritable'],
                '文本':状态['apiKey']['text'],
                '已配置':已配,
                '状态文字':'已配置密钥。' if 已配 else '未配置密钥；仅使用 DeepSeek 账号模型的对话可以通过默认接口地址搜索。',
                '编辑回调':改密钥,
            }),
            ('地址',取值字段,{
                '标识':'plugin-config-web-search-endpoint',
                '标题':'接口地址',
                '提示':'留空则使用提供方默认地址。',
                '非法说明':'请填数字；留空表示使用默认值。',
                '禁用':not 状态['writable'],
                '文本':地址['text'],
                '已覆盖':地址['overridden'],
                '非法':地址['invalid'],
                '编辑回调':改地址,
                '复位回调':复地址,
            }),
            ('次数',取值字段,{
                '标识':'plugin-config-web-search-max-uses',
                '标题':'单次请求最多搜索次数',
                '提示':'一次请求在必须作答前最多可以搜索多少次。',
                '非法说明':'请填数字；留空表示使用默认值。',
                '数字':True,
                '禁用':not 状态['writable'],
                '文本':次数['text'],
                '已覆盖':次数['overridden'],
                '非法':次数['invalid'],
                '编辑回调':改次数,
                '复位回调':复次数,
            }),
        )
