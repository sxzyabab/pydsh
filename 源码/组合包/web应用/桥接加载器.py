'页面打开后要补进文档的主题样式。其余桥接垫片已由真实插件取代'
import os

客户端目录=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
客户端目录=os.path.join(客户端目录,'客户端')

__all__=['挂上桥接主题样式']


def 挂上桥接主题样式(页面):
    '页面打开后再把主题样式挂进这一页。每页各插一份，同一页同一文件只插一次'
    样式目录=os.path.join(客户端目录,'ui_主题','样式')
    文件表=(
        ('base.css','基线.css'),
        ('corner-shape.css','角形态.css'),
        ('design-platform.css','设计平台.css'),
        ('focus.css','聚焦.css'),
        ('onboarding.css','上手引导.css'),
        ('scrollbar.css','滚动条.css'),
        ('gradient-shadow-text.css','渐变阴影.css'),
        ('shiki.css','代码高亮.css'),
    )
    for 标识,文件名 in 文件表:
        页面.挂载样式(({
            '样式类型':'css文件',
            '内容':os.path.join(样式目录,文件名),
            'ID':标识,
        },))