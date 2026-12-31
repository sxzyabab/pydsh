'交互消息在每段末尾提供显示或隐藏这一个值的控件。每次挂载从遮挡开始'
from __future__ import annotations
lazy import re
lazy from .凭证掩码 import 掩码字符

编译正则=re.compile
转义正则=re.escape
掩码段=编译正则('('+转义正则(掩码字符)+'+)')#连续掩码字符，用来把遮挡结果拆开画

__all__=['掩码段']
