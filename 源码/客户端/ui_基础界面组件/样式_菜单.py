'菜单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='menu'
前缀=f'[data-dsh-css="{样式模块}"]'
#列是 菜单表面 建的，带的是 menu-surface 的标记，门户时还会被送到 body，不再是菜单根的后代。
#所以列上的位置规则按列自己的模块名与 data-anchor-side / data-anchor-align 写，两种路径都成立
列='[data-dsh-css="menu-surface"].菜单列'

样式文本=f'''
{前缀}.菜单{{ {样式({
    '定位':'relative','显示':'inline-flex',
})} }}

{列},{前缀}.子菜单{{ {样式({
    '盒模型':'border-box','显示':'flex','弹性方向':'column','间距':0,
    '内边距':f'4{像素}',
    '背景':变量('dsw-specific-menu'),
    '边框圆角':变量('dsw-radius-lg'),
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{列}{{ {样式({
    '定位':'absolute','上':f'calc(100% + 4{像素})','左':0,
    '层叠顺序':100,
    '最小宽度':f'min(144{像素}, calc(100vw - 24{像素}))',
    '最大宽度':f'min(360{像素}, calc(100vw - 24{像素}))',
})} }}

/* 上方展开：贴锚的上边，底边接在锚的 4px 之外 */
{列}[data-anchor-side='top']{{ {样式({
    '上':'auto','下':f'calc(100% + 4{像素})',
})} }}

/* 右对齐：列贴着锚的右边往左长 */
{列}[data-anchor-align='end']{{ {样式({
    '左':'auto','右':0,
})} }}

{前缀}.子菜单{{ {样式({
    '定位':'absolute','下':f'-4{像素}','左':f'calc(100% + 4{像素})',
    '层叠顺序':101,'最小宽度':f'163{像素}',
})} }}

button{前缀}.菜单项{{ {样式({
    '宽度':'100%','高度':'auto','最小高度':f'34{像素}',
    '内边距':f'6{像素} 8{像素}','边框':0,
    '主轴对齐':'flex-start','交叉轴对齐':'center','间距':f'6{像素}',
    '弹性换行':'nowrap',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','盒阴影':'none',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':400,
    '光标':'pointer','显示':'flex','文本对齐':'left',
})} }}

@media (hover: hover){{
    button{前缀}.菜单项:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
    button{前缀}.菜单项.菜单危险:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    })} }}
}}

/* 方向键移动的是真实焦点，键盘所在行拿同一层底色；默认焦点环叠上去就是两道 */
button{前缀}.菜单项:focus-visible:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),'轮廓':'none',
})} }}

button{前缀}.菜单项.菜单危险{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

/* 选中用的是普通底色，标记交给尾部的勾 */
button{前缀}.菜单项.菜单选中{{ {样式({'背景':'transparent'})} }}

button{前缀}.菜单项:disabled{{ {样式({
    '不透明度':0.4,'光标':'not-allowed',
})} }}

{前缀}.菜单标{{ {样式({
    '内边距':f'6{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'15{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.菜单隔{{ {样式({
    '高度':f'0.5{像素}','外边距':f'3{像素} 8{像素}',
    '背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.菜单脚{{ {样式({
    '弹性':'none','显示':'flex','弹性方向':'column',
    '上外边距':f'3{像素}','上内边距':f'3{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'菜单样式',
}]
