'智能体预设注册表这一行的插件配置模式'
from ...依赖.schemastery import 字符串字段

__all__=['配置']

配置={
    'default':字符串字段(可空=False),#部署默认：调用方没指名预设时用它
    'selectedDefault':字符串字段(),#用户设的默认，覆盖部署默认
}
