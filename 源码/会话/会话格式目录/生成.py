'直接导入使当前格式可读性独立于已挂载插件'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.会话 import 会话格式版本
lazy from ..会话格式 import 创建会话格式目录
lazy from ..会话格式 import 已发布v4会话格式编解码器
lazy from .当前版本 import 当前版本恢复工具

@数据类(frozen=True)
class 会话格式目录装配:
    '第一方目录的进程内装配值：当代版本与编解码器列表只此一份，恢复回调不进值'
    当代版本:int
    编解码器列表:tuple
    当代编码器:object

    def 转字典(自身)->dict:
        '按会话格式目录的既有选项键生成边界字典；目录编译器只认这些键'
        return {
            'currentVersion':自身.当代版本,
            'codecs':list(自身.编解码器列表),
            'currentEncoder':自身.当代编码器,
            'restoreCurrent':当前版本恢复工具.恢复产物,
            'restoreCurrentHeader':当前版本恢复工具.恢复头,
        }

#本构建只读写当代格式，旧版本由目录明确拒绝，因此注册表里只有 v4 一个编解码器
第一方目录装配=会话格式目录装配(
    会话格式版本,
    (已发布v4会话格式编解码器,),
    已发布v4会话格式编解码器,
)

会话格式目录选项=第一方目录装配.转字典()

会话格式目录=创建会话格式目录(会话格式目录选项)
