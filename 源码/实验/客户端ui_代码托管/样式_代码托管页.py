'代码托管页的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-tab'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    变量('forge-fill'):变量('dsw-static-neutral-50'),
    '显示':'flex','弹性方向':'column','间距':f'10{像素}',
    '高度':'100%','最小高度':0,'盒模型':'border-box',
    '内边距':f'12{像素}','垂直溢出':'auto',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':f'20{像素}',
})} }}

body[data-ds-dark-theme] {前缀}.root{{ {样式({
    变量('forge-fill'):变量('dsw-static-neutral-850'),
})} }}

{前缀}.centered{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center',
    '主轴对齐':'center','间距':f'8{像素}','高度':'100%',
    '盒模型':'border-box','内边距':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '文本对齐':'center',
})} }}

{前缀}.disconnected{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.checkout{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'内边距':f'8{像素} 10{像素}',
    '边框圆角':变量('dsw-radius-sm'),'背景':变量('forge-fill'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.checkout:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.checkout[data-missing],
{前缀}.checkout[data-missing] .checkoutBranch{{ {样式({
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.checkoutName{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.checkoutIcon{{ {样式({'弹性':'none'})} }}

{前缀}.checkoutBranch{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '字体族':变量('ds-font-family-code'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.checkoutNote{{ {样式({'弹性':'none','左外边距':'auto'})} }}

{前缀}.checkout .checkoutCopy{{ {样式({
    '宽度':f'24{像素}','高度':f'24{像素}',
    '外边距':f'-3{像素} -4{像素} -3{像素} 0',
})} }}

{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.sectionHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','内边距':f'4{像素} 2{像素} 0',
})} }}

{前缀}.sectionTitle{{ {样式({
    '外边距':0,'最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.iconButton{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'28{像素}','高度':f'28{像素}',
    '内边距':0,'边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.iconButton:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

@media (hover: hover){{
    {前缀}.iconButton:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.banner{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-start',
    '间距':f'8{像素}','内边距':f'10{像素} 12{像素}',
    '边框圆角':变量('dsw-radius-sm'),'背景':变量('forge-fill'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.bannerDetail{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}','溢出换行':'anywhere',
})} }}

{前缀}.bannerCommand{{ {样式({
    '最大宽度':'100%','颜色':变量('dsw-alias-label-secondary'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'12{像素}','行高':f'18{像素}','溢出换行':'anywhere',
})} }}

{前缀}.bannerAction{{ {样式({'弹性':'none'})} }}

{前缀}.empty{{ {样式({'内边距':f'32{像素} 16{像素}','文本对齐':'center'})} }}

{前缀}.emptyTitle{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.emptyHint{{ {样式({
    '外边距':f'4{像素} 0 0','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.list{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.change{{ {样式({
    '最小宽度':0,'边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.changeHead{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'2{像素}',
    '最小宽度':0,'内边距':f'12{像素} 8{像素} 10{像素} 14{像素}',
})} }}

{前缀}.changeHead > .glyph{{ {样式({
    '外边距':f'3{像素} 10{像素} 0 0',
})} }}

{前缀}.changeHead > .iconButton{{ {样式({'上外边距':f'-3{像素}'})} }}

{前缀}.headText{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','间距':f'2{像素}',
    '最小宽度':0,'上内边距':f'1{像素}',
})} }}

{前缀}.changeTitle{{ {样式({
    '显示':'-webkit-box','溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '字重':500,'行高':f'20{像素}','文本装饰':'none',
    '溢出换行':'anywhere','-webkit-box-orient':'vertical',
    '-webkit-line-clamp':2,
})} }}

{前缀}.change:not([data-expanded]) .changeTitle{{ {样式({
    '-webkit-line-clamp':1,
})} }}

@media (hover: hover){{
    {前缀}.changeTitle:hover{{ {样式({
        '颜色':变量('dsw-alias-label-primary'),
        '文本装饰':'underline','下划线偏移':f'2{像素}',
    })} }}
}}

{前缀}.changeTitle:focus-visible,
{前缀}.rowButton:focus-visible,
{前缀}.checkoutName:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.meta{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':0,'内边距':f'1{像素} 0',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','数字变体':'tabular-nums','行高':f'18{像素}',
})} }}

{前缀}.glyph{{ {样式({'显示':'inline-flex','弹性':'none'})} }}

{前缀}.tinted{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.tinted[data-tone='open']{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.tinted[data-tone='blocked']{{ {样式({
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.tinted[data-tone='merged']{{ {样式({
    '颜色':变量('dsw-alias-state-done-primary'),
})} }}

{前缀}.tinted[data-tone='closed']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '过渡':'transform 120ms ease',
})} }}

{前缀}.chevronOpen{{ {样式({'变换':'rotate(180deg)'})} }}

{前缀}.ellipsis{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.diff{{ {样式({
    '显示':'inline-flex','间距':f'8{像素}','数字变体':'tabular-nums',
})} }}

{前缀}.added{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.deleted{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.ci{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'5{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.ci[data-tone='error'],
{前缀}.flag[data-flag='changesRequested'],
{前缀}.flag[data-flag='conflicting']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.flag{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.finished{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.finished[data-tone='merged']{{ {样式({
    '颜色':变量('dsw-alias-state-done-primary'),
})} }}

{前缀}.notice{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','内边距':f'0 10{像素} 10{像素} 33{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.rows{{ {样式({
    '显示':'grid',
    '网格列模板':'24px minmax(32px, max-content) minmax(0, 1fr) 22px',
    '间距':f'2{像素} 10{像素}','内边距':f'4{像素} 6{像素} 6{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.row{{ {样式({
    '显示':'grid','网格列':'1 / -1','网格列模板':'subgrid',
    '交叉轴对齐':'center','列间距':f'10{像素}','盒模型':'border-box',
    '宽度':'100%','最小高度':f'34{像素}','外边距':0,
    '内边距':f'0 10{像素} 0 8{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','文本对齐':'left',
})} }}

{前缀}.rowWide{{ {样式({'网格列':'2 / 4'})} }}

{前缀}.rowButton{{ {样式({'光标':'pointer'})} }}

{前缀}.rowButton[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

@media (hover: hover){{
    {前缀}.rowButton:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.rowIcon{{ {样式({
    '显示':'inline-flex','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.rowLabel{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.rowChevron{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.rowValue{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':0,'溢出换行':'anywhere',
})} }}

{前缀}.rowValue[data-tone='error']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.rowValue[data-tone='success']{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.rowValue[data-tone='merged']{{ {样式({
    '颜色':变量('dsw-alias-state-done-primary'),
})} }}

{前缀}.rowValue[data-tone='closed']{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.checksAnchor{{ {样式({
    '显示':'grid','网格列':'1 / -1','网格列模板':'subgrid',
})} }}

{前缀}.checksList{{ {样式({'最小宽度':f'280{像素}'})} }}

{前缀}.checkItem{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}',
    '宽度':'100%','最小宽度':0,
})} }}

{前缀}.checkTime{{ {样式({
    '弹性':'none','左外边距':'auto',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}',
})} }}

{前缀}.checkGlyph{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.pass{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.fail{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.running{{ {样式({'颜色':变量('dsw-alias-state-warn-primary')})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'2{像素} 14{像素} 12{像素}',
})} }}

{前缀}.primaryAction{{ {样式({
    '高度':f'32{像素}','内边距':f'0 14{像素}',
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.method{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.methodNote{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'12{像素}',
})} }}

{前缀}.titleIcon{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.titleText{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'代码托管页样式',
}]
