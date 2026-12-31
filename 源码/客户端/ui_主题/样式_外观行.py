'外观行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='appearance'
前缀=f'[data-dsh-css="{样式模块}"]'

#三张外观卡按自身行宽排：够宽就并排三等分，行内宽不足 359 时竖成一列。
#容器查询按行宽而不是视口，设置面板被塞进窄栏时跟着收
样式文本=f'''
{前缀}.group{{ {样式({
    '容器':'appearance / inline-size',
    '最小宽度':0,
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.cubeRow{{ {样式({
    '显示':'grid','网格列模板':'repeat(3, minmax(0, 1fr))','间距':f'8{像素}',
})} }}

@container appearance (max-width: 359px){{
    {前缀}.cubeRow{{ {样式({'网格列模板':'minmax(0, 1fr)'})} }}
}}

/* 描边常备透明，未选中时只占位不画；选中才由 --appearance-selected-border 上色 */
{前缀}.themeCube{{ {样式({
    '盒模型':'border-box','最小宽度':0,
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center','主轴对齐':'center',
    '间距':f'4{像素}','内边距':f'20{像素} 12{像素}',
    '边框':f'0.5{像素} solid transparent',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.themeCube:hover:not({前缀}.selected){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.selected{{ {样式({
    '背景':变量('dsw-alias-appearance-selected-fill'),
    '边框颜色':变量('dsw-alias-appearance-selected-border'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'外观行样式',
}]
