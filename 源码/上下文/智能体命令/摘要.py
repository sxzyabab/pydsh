'工作区指令去重所用的内容身份'
from __future__ import annotations
lazy from ...基础设施.通用工具 import 摘要十六进制


class 指令摘要工具:
    '一份指令正文的两份内容身份：精确身份给会话状态比对，去空白身份给按目录去重'
    @staticmethod
    def 精确(内容:str)->str:
        '计算指令加载与会话状态共用的内容身份。返回小写十六进制 SHA-1 摘要'
        return 摘要十六进制(内容,'sha1')

    @staticmethod
    def 去空白(内容:str)->str:
        '计算按目录去重所用的空白不敏感身份。哈希前去掉首尾空白，因此仅外围空白不同的符号链接或字节拷贝兄弟仍折叠为同一份渲染文件'
        return 指令摘要工具.精确(内容.strip())
