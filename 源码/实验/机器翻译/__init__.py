'匿名文本翻译，可选把结果写进耐久会话，在途记下未结束的翻译线程。提供方为 google、bing、deepseek-account 或 deepseek-official，配方是缓存身份里的协议指纹'
from . import 存储,异常,提供方,深求,类型,机器翻译
from .异常 import 翻译错误,翻译会话未激活
from .类型 import 读取易失,码元数
from .机器翻译 import 机器翻译,配置,配置模式

__all__=['机器翻译','翻译错误','翻译会话未激活','读取易失','码元数']

default=机器翻译
