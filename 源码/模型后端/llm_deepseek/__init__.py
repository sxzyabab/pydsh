'向 llm 注册 deepseek-official 提供方适配器'
lazy from . import 异常,配置与入口,文件与上传,模型与定价,线路
lazy from .配置与入口.应用 import 深求装配工具,llm_deepseek插件
lazy from .配置与入口.配置 import 配置,深求配置,目录条目,适配器选项工具,默认接口密钥环境
lazy from .异常 import 深求配置错误#配置校验失败
lazy from .线路.适配器 import 深求适配器
lazy from .线路.请求扩展 import 扩展准备结果
lazy from .模型与定价.模型信息 import 模型信息工具

__all__=(
    'llm_deepseek插件','深求适配器','模型信息工具','深求配置错误',
    '深求装配工具',
    '配置','深求配置','目录条目','适配器选项工具','默认接口密钥环境','扩展准备结果',
)

default=llm_deepseek插件
