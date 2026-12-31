'账号须知的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='账号须知'
前缀=f'[data-dsh-css="{样式模块}"]'

#侧栏默认宽 280 减每侧 10；侧栏拖宽拖窄时本卡宽度仍固定
样式文本=f'''
{前缀}.card{{ {样式({
    '定位':'fixed','层叠顺序':40,'盒模型':'border-box',
    '宽度':f'260{像素}','最大宽度':'calc(100vw - 16px)',
    '内边距':f'20{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':f'16{像素}',
    '背景':变量('dsw-specific-input-major'),
    '盒阴影':f'0 2{像素} 4{像素} #0000000d',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.copy{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '溢出换行':'anywhere',
})} }}

{前缀}.copy p{{ {样式({
    '外边距':0,'空白':'pre-wrap',
})} }}

{前缀}.title{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'2{像素}',
    '行高':f'20{像素}','字重':500,
})} }}

{前缀}.icon{{ {样式({
    '显示':'flex','弹性':'none',
    '宽度':f'14{像素}','高度':f'14{像素}','上外边距':f'1{像素}',
    '颜色':变量('dsw-alias-brand-primary-new-colorprimary-new-color'),
})} }}

{前缀}.close{{ {样式({
    '定位':'absolute','上':f'6{像素}','右':f'6{像素}',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}','内边距':f'4{像素}',
    '边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-caption'),'光标':'pointer',
})} }}

{前缀}.close:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}','边框圆角':f'4{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'账号须知样式',
}]
