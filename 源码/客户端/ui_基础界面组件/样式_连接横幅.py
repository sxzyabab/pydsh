'连接横幅的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

#本目录无组件引用此 css，模块名按文件推断，待人确认
样式模块='connection-banner'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.banner{{ {样式({
    '定位':'fixed','上':0,'左':0,'右':0,'层叠顺序':100,
    '内边距':f'4{像素} 12{像素}','文本对齐':'center',
    '字号':f'12{像素}','行高':f'18{像素}',
    '背景':变量('dsw-alias-state-error-primary'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'连接横幅样式',
}]
