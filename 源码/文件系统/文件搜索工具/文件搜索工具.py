'登记面向模型的 glob 与 grep。以前台参数跑打包的 ripgrep，不经 shell'
from ...依赖.schemastery import 布尔字段,数字字段
from ...工具.超时 import 定时器延迟上限毫秒
from . import (
    呈现,
    异常,
    搜索管道,
    检索,
    直接调用,
    通配,
)

__all__=[
    '配置','文件搜索工具插件',
    '呈现','异常','搜索管道','检索','直接调用','通配',
]

配置={
    'glob':布尔字段(默认值=True),
    'grep':布尔字段(默认值=True),
    'sampleOverCapGlobResults':布尔字段(可空=False),
    'globMaxResults':数字字段(默认值=通配.通配最大结果数),
    'grepMaxMatches':数字字段(默认值=检索.检索最大命中数),
    'grepMaxLineBytes':数字字段(默认值=检索.检索最大行字节),
    'searchMetaMaxBytes':数字字段(默认值=搜索管道.搜索元最大字节),
    'rawOutputMaxBytes':数字字段(默认值=搜索管道.原始输出最大字节),
    'graceMs':数字字段(默认值=搜索管道.搜索宽限毫秒),
    'stderrMaxBytes':数字字段(默认值=搜索管道.搜索标准错误最大字节),
    'timeoutMs':数字字段(默认值=搜索管道.搜索超时毫秒),
}

def 断言正整数(参数名,参数值):
    '条数、字节和毫秒都必须是正整数'
    if isinstance(参数值,bool):
        raise 异常.搜索参数非法(f'tool-fs-search：{参数名} 必须是正整数')
    if isinstance(参数值,float) and 参数值.is_integer():
        参数值=int(参数值)
    if not isinstance(参数值,int) or 参数值<1:
        raise 异常.搜索参数非法(f'tool-fs-search：{参数名} 必须是正整数')
    return 参数值

class 文件搜索工具插件:
    """注册 glob 与 grep。配置键是插件配置字段，只在这里读，然后收成上限。
    """
    依赖=['tools','systemPrompt','subprocess','workingDirectory']
    可选依赖=['spillStore']#超额结果存溢出存储；没有就只在警告里说明
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        #条数、字节和 graceMs 先收成正整数，再登记 glob 与 grep
        通配最大=断言正整数('globMaxResults',配置值['globMaxResults'])
        检索命中=断言正整数('grepMaxMatches',配置值['grepMaxMatches'])
        检索行字节=断言正整数('grepMaxLineBytes',配置值['grepMaxLineBytes'])
        元字节=断言正整数('searchMetaMaxBytes',配置值['searchMetaMaxBytes'])
        原始字节=断言正整数('rawOutputMaxBytes',配置值['rawOutputMaxBytes'])
        宽限=断言正整数('graceMs',配置值['graceMs'])
        if 宽限>定时器延迟上限毫秒:
            raise 异常.搜索参数非法(f'tool-fs-search：graceMs 不得超过 {定时器延迟上限毫秒}')
        标准误字节=断言正整数('stderrMaxBytes',配置值['stderrMaxBytes'])
        超时=断言正整数('timeoutMs',配置值['timeoutMs'])
        通配.应用通配工具(上下文,通配.通配上限(
            配置值['sampleOverCapGlobResults'],
            通配最大,
            元字节,
            原始字节,
            宽限,
            标准误字节,
            超时,
        ),配置值['glob'])
        检索.应用检索工具(上下文,检索.检索上限(
            检索命中,
            检索行字节,
            元字节,
            原始字节,
            宽限,
            标准误字节,
            超时,
        ),配置值['grep'])

default=文件搜索工具插件
