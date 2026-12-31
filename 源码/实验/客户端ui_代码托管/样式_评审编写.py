'评审编写的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-review-composer'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root,
{前缀}.thread{{ {样式({
    '盒模型':'border-box','宽度':'calc(100% - 20px)',
    '最大宽度':f'680{像素}','外边距':f'10{像素}','内边距':f'12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'var(--dsw-font-xs-13)','字体族':'Inter, var(--dsw-font-family)',
    '空白':'normal',
})} }}

{前缀}.root{{ {样式({
    '背景':变量('dsw-alias-bg-layer-2'),
    '边框圆角':变量('dsw-radius-lg'),
})} }}

{前缀}.root:focus-within{{ {样式({
    '边框颜色':变量('dsw-alias-border-l4'),
})} }}

{前缀}.root[data-split][data-side="R"],
{前缀}.thread[data-split][data-side="R"]{{ {样式({
    '行起始外边距':'clamp(10px, calc(100% - 700px), calc(50% + 10px))',
})} }}

{前缀}.title{{ {样式({
    '下外边距':f'12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.input{{ {样式({
    '显示':'block','盒模型':'border-box','宽度':'100%',
    '高度':f'88{像素}','最小高度':f'88{像素}','包含':'strict',
    '内边距':f'10{像素} 12{像素}','调整大小':'vertical',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),'轮廓':'none',
    '背景':变量('dsw-alias-bg-layer-3'),
    '颜色':变量('dsw-alias-label-primary'),'字体':'inherit',
})} }}

{前缀}.input::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),
})} }}

{前缀}.input:focus{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.root .input{{ {样式({
    '内边距':0,'边框':0,'边框圆角':0,'背景':'transparent',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '主轴对齐':'flex-end','间距':f'8{像素}',
    '上内边距':f'10{像素}','上外边距':f'10{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.cancel{{ {样式({'行结束外边距':'auto'})} }}

{前缀}.error{{ {样式({
    '上外边距':f'8{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.gitAction{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'stretch',
})} }}

{前缀}.gitMain{{ {样式({
    '起始结束圆角':0,'结束结束圆角':0,
})} }}

{前缀}.gitArrow{{ {样式({
    '宽度':f'30{像素}','内边距':0,
    '起始起始圆角':0,'结束起始圆角':0,
    '行起始边框':'0.5px solid color-mix(in srgb, var(--dsw-alias-label-primary-foreground) 25%, transparent)',
})} }}

{前缀}.threadHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap',
    '间距':f'8{像素}','下外边距':f'8{像素}',
})} }}

{前缀}.author{{ {样式({'字重':500})} }}

{前缀}.range{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.commentBody{{ {样式({
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.threadActions{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'4{像素}',
    '外边距':f'8{像素} -8{像素} -4{像素}',
})} }}

{前缀}.gutter{{ {样式({'定位':'relative'})} }}

{前缀}.line{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','内边距':0,
    '颜色':'inherit','文本对齐':'inherit','光标':'pointer',
    '边框':0,'边框圆角':0,'背景':'transparent',
    '字体':'inherit','用户选择':'none','触摸动作':'pan-y',
})} }}

{前缀}.selected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '轮廓':f'1{像素} solid var(--dsw-alias-border-l2)',
    '轮廓偏移':f'-1{像素}',
})} }}

@media (hover: hover){{
    {前缀}.line:hover{{ {样式({
        '颜色':变量('dsw-alias-state-business-primary'),
    })} }}
}}

@media (pointer: coarse){{
    {前缀}.input{{ {样式({'字号':f'16{像素}'})} }}
    {前缀}.line{{ {样式({'最小高度':f'28{像素}'})} }}
}}

{前缀}.add{{ {样式({
    '定位':'absolute','行起始内嵌':f'2{像素}','上':'50%',
    '变换':'translateY(-50%)','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'22{像素}','高度':f'22{像素}','内边距':0,'边框':0,
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
    '光标':'pointer','用户选择':'none',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'评审编写样式',
}]
