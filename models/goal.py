from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class StudyGoal(models.Model):
    _name = 'study.goal'
    _description = 'Student Milestones & Goals'
    _inherit = ['mail.thread', 'mail.activity.mixin']


    target = fields.Char(string="Goal Milestone Objective", required=True)
    deadline = fields.Date(string="Target Deadline Date")
    
    target_hours = fields.Float(string="Required Deep-Work Hours", default=10.0, required=True)
    completion_percent = fields.Integer(string="Current Completion (%)", compute="_compute_goal_progress", store=True, default=0, compute_sudo=True)

    # Relational Links
    student_id = fields.Many2one('study.student', string="Student Reference", ondelete='cascade', required=True)
    course_id = fields.Many2one('study.course', string="Target Course")

    state = fields.Selection([
        ('draft', 'Draft Milestone'),
        ('active', 'Active Hustle'),
        ('done', 'Milestone Achieved'),
        ('failed', 'Overdue / Failed')
    ], string="Goal State Status", default='draft', compute="_compute_goal_progress", store=True, compute_sudo=True, readonly=False)
    
    @api.constrains('completion_percent')
    def _check_percentage_bounds(self):
        for rec in self:
            if rec.completion_percent < 0 or rec.completion_percent > 100:
                raise ValidationError(_("System Constraint Error! Completion percentage must fall safely between 0% and 100%."))
    
    @api.model
    def cron_check_overdue_goals(self):
        today = fields.Date.context_today()
        
        overdue_goals = self.search([
            
            ('state','=','active'),
            ('deadline','<',today)
        ])
        
        for goal in overdue_goals:
            goal.write({'state':'failed'})
            
            if goal.student_id:
                new_score = max(0, goal.student_id.productivity_score - 15)
                goal.student_id.write({'productivity_score':new_score})
    
    @api.depends('student_id','course_id','target_hours','student_id.session_ids.time_spent','student_id.session_ids.state')
    def _compute_goal_progress(self):
        for rec in self:
            if not rec.student_id or rec.target_hours <= 0:
                rec.completion_percent = 0
                continue
            
            domain = [
                
                ('student_id', '=', rec.student_id.id),
                ('state', 'in', ['submitted', 'approved', 'locked'])
            ]
            
            if rec.course_id:
                domain.append(('course_id', '=', rec.course_id.id))
            
            sessions = self.env['study.session'].search(domain)
            total_logged_hours = sum(sessions.mapped('time_spent'))
            
            calculated_pct = int((total_logged_hours / rec.target_hours) * 100 )
            rec.completion_percent = min(100, max(0, calculated_pct))
            
            if rec.completion_percent >= 100:
                if rec.state in ['draft', 'active']:
                    rec.state = 'done'
                    message_body = _("🌟 <b>Milestone Achieved!</b> Excellent work, %s has successfully completed the goal: <i>%s</i>!") % (rec.student_id.name, rec.target)
                    rec.message_post(body=message_body)
            elif rec.completion_percent > 0:
                rec.state = 'active'
            else:
                rec.state = 'draft'