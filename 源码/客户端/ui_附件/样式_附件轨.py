'附件轨的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='attachment-rail'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'relative','最小宽度':0,
})} }}

{前缀}.rail{{ {样式({
    '显示':'flex','交叉轴对齐':'stretch','间距':f'10{像素}',
    '水平溢出':'auto','垂直溢出':'hidden',
    '滚动行为':'smooth',
    '滚动条宽度':'none',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.rail::-webkit-scrollbar{{ {样式({'显示':'none'})} }}

{前缀}.item{{ {样式({'弹性':'none','高度':f'64{像素}'})} }}

{前缀}.thumbnail{{ {样式({
    '宽度':f'64{像素}','高度':f'64{像素}','内边距':0,'溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '光标':'zoom-in',
})} }}

{前缀}.thumbnail img{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','对象适应':'cover',
})} }}

{前缀}.remove{{ {样式({
    '定位':'absolute','上':f'4{像素}','右':f'4{像素}','层叠顺序':1,
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}','内边距':0,
    '边框':'none','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-button-contrast-fill'),
    '颜色':变量('dsw-alias-label-primary-inverted'),
    '光标':'pointer','不透明度':0,
    '过渡':'opacity 0.2s ease-in-out',
})} }}

{前缀}.item:hover {前缀}.remove,{前缀}.remove:focus-visible{{ {样式({
    '不透明度':1,
})} }}

@media (pointer: coarse){{
    {前缀}.remove{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.remove{{ {样式({'过渡':'none'})} }}
    {前缀}.rail{{ {样式({'滚动行为':'auto'})} }}
}}

{前缀}.arrow{{ {样式({
    '定位':'absolute','上':'50%','层叠顺序':2,
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','内边距':0,'边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-specific-input-major'),
    '颜色':变量('dsw-alias-label-secondary'),
    '盒阴影':变量('dsw-elevation-panel'),
    '光标':'pointer','变换':'translateY(-50%)',
})} }}

{前缀}.arrow:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
})} }}

{前缀}.arrowLeft{{ {样式({'左':f'4{像素}'})} }}

{前缀}.arrowRight{{ {样式({'右':f'4{像素}'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-attachment-rail',
}]
