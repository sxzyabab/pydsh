'向 llm 注册 deepseek-official 提供方适配器'
from . import 异常,配置与入口,文件与上传,模型与定价,线路
from .配置与入口.应用 import 准备深求设置,组装深求公共钩子,绑定深求路由,llm_deepseek插件
from .配置与入口.配置 import 配置,深求配置,目录条目,朴素选项,解析适配器选项,默认接口密钥环境
from .异常 import 深求配置错误#配置校验失败
from .线路.适配器 import 深求适配器
from .线路.请求扩展 import 扩展准备结果
from .模型与定价.模型信息 import 目录模型信息

__all__=(
    'llm_deepseek插件','深求适配器','目录模型信息','深求配置错误',
    '准备深求设置','组装深求公共钩子','绑定深求路由',
    '配置','深求配置','目录条目','朴素选项','解析适配器选项','默认接口密钥环境','扩展准备结果',
)

default=llm_deepseek插件
