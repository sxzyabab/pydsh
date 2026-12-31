'英雄壳的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='hero-shell'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '高度':'100%','最小宽度':0,'内边距':f'0 24{像素}',
})} }}

{前缀}.stack{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'stretch',
    '间距':f'12{像素}','宽度':'100%',
    '最大宽度':变量('dsh-composer-card-max-width'),'溢出':'visible',
})} }}

{前缀}.headline{{ {样式({
    '显示':'grid','网格列模板':f'34{像素} auto auto','列间距':f'10{像素}',
    '交叉轴对齐':'center','主轴对齐':'center',
    '字号':f'26{像素}','行高':f'32{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.headlineText{{ {样式({'网格行':1,'网格列':2})} }}

{前缀}.previewBadge{{ {样式({
    '网格行':1,'网格列':3,'自身交叉轴对齐':'start',
    '上外边距':f'2{像素}','左外边距':f'-3{像素}',
    '内边距':f'1{像素} 7{像素} 0',
    '边框':f'1{像素} solid var(--dsw-alias-interactive-bg-hover)',
    '边框圆角':f'24{像素}',
    '背景':变量('dsw-alias-state-business-tertiary'),
    '颜色':变量('dsw-alias-label-primary-bluish'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'12{像素}','行高':f'18{像素}','字重':500,'空白':'nowrap',
})} }}

{前缀}.fishHitbox{{ {样式({
    '网格行':1,'网格列':1,'显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
})} }}

{前缀}.fish{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '变换原点':'50% 60%',
})} }}

@keyframes hero-shell-hero-fish-swim{{
    0%, 100%{{ {样式({'变换':'translate(0, 0) rotate(0deg)'})} }}
    35%{{ {样式({'变换':'translate(-1px, -1px) rotate(-5deg)'})} }}
    70%{{ {样式({'变换':'translate(1px, 0) rotate(3deg)'})} }}
}}

@media (hover: hover) and (prefers-reduced-motion: no-preference){{
    {前缀}.fishHitbox:hover {前缀}.fish{{ {样式({
        '动画':'hero-shell-hero-fish-swim var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
    })} }}
}}

{前缀}.body{{ {样式({
    '定位':'relative','显示':'flex','弹性方向':'column',
    '间距':f'12{像素}','最小宽度':0,'溢出':'visible',
})} }}

{前缀}.body > *{{ {样式({
    '定位':'relative','层叠顺序':1,
})} }}

{前缀}.body > {前缀}.workspaceRow{{ {样式({
    '层叠顺序':10,'显示':'flex','交叉轴对齐':'center',
    '最小宽度':0,'左内边距':f'8{像素}',
})} }}

{前缀}.workspace{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最大宽度':f'min(100%, 360{像素})','最小高度':f'28{像素}',
    '内边距':f'0 8{像素}','边框':'none','边框圆角':f'16{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':500,'光标':'pointer',
})} }}

{前缀}.workspace:not(:disabled):hover,{前缀}.workspace[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.workspace:disabled{{ {样式({'光标':'default'})} }}

{前缀}.folder{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.workspaceLabel{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.modalInput{{ {样式({
    '盒模型':'border-box','宽度':'100%','高度':f'44{像素}',
    '内边距':f'7{像素} 14{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'22{像素}','轮廓':'none','背景':'transparent',
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.modalInput::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.modalInput:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),
})} }}

{前缀}.modalAction{{ {样式({'最小宽度':f'72{像素}'})} }}

{前缀}.modalError{{ {样式({
    '上外边距':f'8{像素}','字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'英雄壳样式',
}]
