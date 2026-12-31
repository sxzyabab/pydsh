'发现区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,秒,视口宽

__all__=['样式模块','所有样式']

样式模块='discover-section'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Discover tab: toolbar, entry list, entry page, and the source and install dialogs. Card, detail, and fact
   metrics follow the Installed tab of the Plugins page. */

{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.marketButton{{ {样式({
    '最大宽度':f'240{像素}','左外边距':f'-8{像素}','字重':500,
})} }}

{前缀}.marketName{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.searchRow{{ {样式({
    '显示':'flex','弹性':1,'交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':f'120{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.searchRow > svg{{ {样式({'弹性':'none'})} }}
{前缀}.searchRow .search{{ {样式({'弹性':1,'最小宽度':0})} }}

{前缀}.categories{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.muted,{前缀}.meta{{ {样式({
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.meta{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}','溢出换行':'anywhere',
})} }}

{前缀}.strong{{ {样式({
    '字号':f'14{像素}','行高':f'20{像素}','字重':500,'溢出换行':'anywhere',
})} }}

{前缀}.error{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.failure{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
})} }}

{前缀}.notice{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '外边距':0,'内边距':f'10{像素} 12{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-state-warn-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.notice > svg{{ {样式({
    '弹性':'none','上外边距':f'2{像素}',
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.cards{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.card{{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'center','间距':f'14{像素}',
    '外边距':f'0 -8{像素}','内边距':f'8{像素}',
    '边框圆角':变量('dsw-radius-xl'),
})} }}

@media (hover: hover){{
    {前缀}.card:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

/* 悬停说明与它的锚。锚名写在锚元素的行内样式上，气泡由摆位样式给出坐标 */
{前缀}.tipHost{{ {样式({'显示':'inline-flex'})} }}
{前缀}.tipHost > .tip{{ {样式({
    '不透明度':0,'过渡':f'opacity 120{秒} ease-out',
})} }}
{前缀}.tipHost:hover > .tip,{前缀}.tipHost:focus-within > .tip{{ {样式({'不透明度':1})} }}
{前缀}.tip{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '宽度':'max-content','最大宽度':f'min(50{视口宽}, calc(100{视口宽} - 24{像素}))',
    '内边距':f'3{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-tooltip-bg'),
    '颜色':变量('dsw-alias-tooltip-label'),
    '字号':f'13{像素}','行高':f'20{像素}','空白':'nowrap',
    '指针事件':'none','层叠顺序':110,
})} }}

{前缀}.icon{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'48{像素}','高度':f'48{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-lg'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.image{{ {样式({'对象适应':'contain'})} }}

{前缀}.main{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.titleRow{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center','间距':f'8{像素}','最小宽度':0,
})} }}

/* The title button covers the whole card, so the card opens the entry; the action stays above it. */
{前缀}.cardOpen{{ {样式({
    '最大宽度':'100%','内边距':0,'边框':0,'背景':'transparent',
    '颜色':'inherit','字体':'inherit',
    '字号':f'14{像素}','行高':f'20{像素}','字重':500,
    '文本对齐':'left','光标':'pointer',
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.cardOpen::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,
    '边框圆角':变量('dsw-radius-xl'),
})} }}

{前缀}.cardOpen:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.cardOpen:focus-visible::after{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.description{{ {样式({
    '显示':'-webkit-box','溢出':'hidden',
    '字号':f'13{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '-webkit-box-orient':'vertical','-webkit-line-clamp':1,
})} }}

{前缀}.cardEnd{{ {样式({
    '定位':'relative','层叠顺序':1,'显示':'inline-flex',
    '弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.blocked{{ {样式({
    '不透明度':0.5,'光标':'not-allowed',
})} }}

{前缀}.more{{ {样式({'自身交叉轴对齐':'center'})} }}

{前缀}.empty{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center',
    '间距':f'8{像素}','内边距':f'64{像素} 0','文本对齐':'center',
})} }}

{前缀}.emptyTitle{{ {样式({
    '外边距':f'8{像素} 0 0','字号':f'14{像素}','行高':f'20{像素}','字重':500,
})} }}

{前缀}.empty > button{{ {样式({'上外边距':f'8{像素}'})} }}

{前缀}.detail{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
})} }}

{前缀}.crumb{{ {样式({
    '显示':'inline-flex','自身交叉轴对齐':'flex-start','交叉轴对齐':'center',
    '间距':f'6{像素}','内边距':0,'边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'12.5{像素}','光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.crumb:hover{{ {样式({
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.crumb:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.crumbIcon{{ {样式({'变换':'rotate(90deg)'})} }}

{前缀}.detailHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'14{像素}',
})} }}

{前缀}.detailTitle{{ {样式({
    '外边距':0,'字号':f'20{像素}','行高':f'28{像素}','字重':500,
})} }}

{前缀}.detailDescription{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'溢出换行':'anywhere',
})} }}

{前缀}.detailSection{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}','上外边距':f'16{像素}',
})} }}

{前缀}.detailDocument{{ {样式({'上外边距':f'16{像素}'})} }}

{前缀}.detailDocument:empty{{ {样式({'显示':'none'})} }}

{前缀}.sectionTitle{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'20{像素}','字重':500,
})} }}

{前缀}.facts{{ {样式({'外边距':0})} }}

{前缀}.facts div{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'16{像素}','最小高度':f'44{像素}',
    '内边距':f'8{像素} 2{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.facts dt{{ {样式({
    '弹性':'none','字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.facts dd{{ {样式({
    '最小宽度':0,'外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '文本对齐':'end','溢出换行':'anywhere',
})} }}

{前缀}.facts code{{ {样式({
    '内边距':f'2{像素} 6{像素}','边框圆角':f'4{像素}',
    '背景':变量('dsw-alias-bg-module-platform'),
    '盒装饰断裂':'clone',
    '字体族':变量('ds-font-family-code'),'字号':f'12{像素}',
})} }}

{前缀}.tags{{ {样式({
    '显示':'flex','弹性换行':'wrap','主轴对齐':'flex-end','间距':f'6{像素}',
})} }}

{前缀}.dialog{{ {样式({
    '宽度':f'min(480{像素}, calc(100{视口宽} - 32{像素}))',
})} }}

{前缀}.dialogBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
})} }}

{前缀}.sourceList,{前缀}.versions{{ {样式({
    '显示':'flex','弹性方向':'column',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.sourceRow,{前缀}.versionRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'8{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.sourceError{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),'溢出换行':'anywhere',
})} }}

{前缀}.sourceForm{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.grow{{ {样式({
    '弹性':1,'最小宽度':0,
})} }}

{前缀}.confirmHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'14{像素}',
})} }}

{前缀}.skeletonFill{{ {样式({
    '背景':变量('dsw-alias-bg-skeleton'),
    '动画':f'{样式模块}-dsh-market-skeleton 2{秒} cubic-bezier(0.36, 0, 0.64, 1) infinite',
})} }}

{前缀}.icon.skeletonFill{{ {样式({
    '边框颜色':'transparent',
})} }}

{前缀}.skeletonBar{{ {样式({
    '显示':'block','高度':f'12{像素}',
    '外边距':f'4{像素} 0','边框圆角':变量('dsw-radius-xs'),
})} }}

{前缀}.skeletonTitle{{ {样式({'宽度':f'min(144{像素}, 60%)'})} }}
{前缀}.skeletonDescription{{ {样式({'宽度':f'min(280{像素}, 85%)'})} }}

@keyframes {样式模块}-dsh-market-skeleton{{
    0%{{ {样式({'不透明度':1})} }}
    40%{{ {样式({'不透明度':0.6})} }}
    80%, 100%{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.skeletonFill{{ {样式({'动画':'none'})} }}
}}

{前缀}.link{{ {样式({
    '颜色':变量('dsw-alias-link'),'溢出换行':'anywhere','文本装饰':'none',
})} }}

@media (hover: hover){{
    {前缀}.link:hover{{ {样式({
        '文本装饰':'underline',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'发现区样式',
}]
