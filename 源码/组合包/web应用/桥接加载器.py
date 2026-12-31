'页面打开后要补进文档的主题样式。其余桥接垫片已由真实插件取代'
from __future__ import annotations
lazy import os
lazy from dataclasses import dataclass as 数据类

__all__=['主题样式表']

客户端目录=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
客户端目录=os.path.join(客户端目录,'客户端')
样式目录=os.path.join(客户端目录,'ui_主题','样式')


@数据类(frozen=True)
class 主题样式项:
    '一份主题样式：样式册里的标识，以及 样式目录 下的文件名'
    标识:str
    文件名:str


class 主题样式表:
    '每页各插一份的主题样式。同一页同一标识只插一次'
    文件表=(
        主题样式项('base.css','基线.css'),
        主题样式项('corner-shape.css','角形态.css'),
        主题样式项('design-platform.css','设计平台.css'),
        主题样式项('focus.css','聚焦.css'),
        主题样式项('onboarding.css','上手引导.css'),
        主题样式项('scrollbar.css','滚动条.css'),
        主题样式项('gradient-shadow-text.css','渐变阴影.css'),
        主题样式项('shiki.css','代码高亮.css'),
    )

    @classmethod
    def 挂上(类,页面:object):
        '把主题样式挂进这一页的样式册'
        for 样式 in 类.文件表:
            页面.挂载样式(({
                '样式类型':'css文件',
                '内容':os.path.join(样式目录,样式.文件名),
                'ID':样式.标识,
            },))
