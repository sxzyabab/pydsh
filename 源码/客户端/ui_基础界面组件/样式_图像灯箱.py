'图像灯箱的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='lightbox'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.backdrop{{ {样式({
    '定位':'fixed','内嵌':0,'层叠顺序':1000,
})} }}

{前缀}.stage{{ {样式({
    '定位':'absolute','内嵌':'var(--dsh-frame-chrome-top, 0px) 0 0',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '内边距':f'40{像素}',
})} }}

{前缀}.mask{{ {样式({
    '定位':'absolute','内嵌':0,
    '背景':变量('dsw-alias-bg-mask-1'),
    '背景滤镜':变量('dsw-mask-blur'),
})} }}

{前缀}.image{{ {样式({
    '定位':'relative',
    '最大宽度':f'min(100%, 1600{像素})','最大高度':'100%',
    '对象适应':'contain','边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-input-major'),'边框':0,
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{前缀}.close{{ {样式({
    '定位':'absolute','上':f'20{像素}','右':f'20{像素}','层叠顺序':1,
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'36{像素}','高度':f'36{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-specific-input-major'),
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

{前缀}.close:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'图像灯箱样式',
}]
