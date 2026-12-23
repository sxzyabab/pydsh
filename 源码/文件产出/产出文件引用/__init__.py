'为 Web 和 SDK 登记同一段文件链接与交付说明'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['产出文件引用插件']

文件引用提示词=(
    '优先在最终回复里展示主要结果，并附简短说明。'
    +'当图片用于说明或对比时，使用 ![Description](</absolute/path/to/image.png>)。提及图片或罗列文件时，使用 [Description](</absolute/path/to/image.png>)。Markdown 文件目标用尖括号包起来，路径含空格时尤其如此。'
    +'不要仅为列出改过的源文件而调用 present，也不要运行命令去检查差异视图会不会出现。'
    +'当单独访问对用户有帮助时，用 present 发布完整交付物，包括图片、Office 文档、电子表格和幻灯片。支持文件卡片的宿主可以展示所呈现文件，并提供预览和打开操作。'
    +'除非单独的卡片增加了有用的访问方式，否则不要重复已经内联展示过的结果。'
    +'在命令、配置表达式和代码块之外，把每一次提到已有文件的地方（包括重复和表格）链接到绝对路径；已知行号时在目标后附加 #L24 或 #L24-L30。'
    +'标签用文件名或清晰别名，只加刚好能区分文件的父目录；不要把完整路径放进标签。默认只用文件名；需要精确位置时附加 :24 或 :24–30，行后缀里不要有 # 或 L。'
)


class 产出文件引用插件:
    '登记桌面文件引用指导，不挂界面'
    依赖=['systemPrompt']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.systemPrompt.段落({
            'name':'ui:deliverable-file-references',
            'order':上下文.systemPrompt.获取段落顺序('DELIVERABLE_FILE_REFERENCES'),
            'text':文件引用提示词,
            'retirement':'The instructions for ui:deliverable-file-references no longer apply.',
        })

default=产出文件引用插件
