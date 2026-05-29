from odoo import models, fields, api,_
from odoo.exceptions import ValidationError,UserError

class StudySession(models.Model):
    _name = 'study.session'
    _description = 'Granular Study Session Tracker'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    topic = fields.Char(string="Topic Under Review", required=True)
    date = fields.Date(string="Session Date", default=fields.Date.context_today)
    time_spent = fields.Float(string="Actual Time Spent (Hours)", default=1.0)
    score = fields.Integer(string="Evaluation Score (%)", default=0)
    notes = fields.Text(string="Session Highlights & Reminders")

    # Relational Links
    student_id = fields.Many2one('study.student', string="Student Reference", ondelete='cascade', required=True)
    course_id = fields.Many2one('study.course', string="Associated Course", required=True)

    mastery_status = fields.Selection([
        ('weak', 'Weak Topic - Needs Revision'),
        ('progressing', 'Progressing Smoothly'),
        ('mastered', 'Mastered Asset')
    ], string="Mastery Level Evaluation", compute="_compute_mastery_status", store=True)
    
    state = fields.Selection([
        
        ('draft','Draft'),
        ('submitted','Submitted'),
        ('approved','Approved'),
        ('locked','Locked'),
        
    ], string="Status",default="draft",required=True, tracking=True)
    
    _sql_constraints = [
        
        ('check_score_range','CHECK(score >= 0 AND score <= 100)',
        '🛑 Database Alert: Evaluation score must strictly be between 0% and 100%!'),
        
        ('check_time_positive','CHECK(time_spent > 0.0)',
        '🛑 Database Alert: Study session duration cannot be zero or negative!')
    ]
    
    @api.depends('time_spent','score')
    def _compute_mastery_status(self):
        for rec in self:
            if rec.score < 50 or rec.time_spent < 0.5:
                rec.mastery_status = 'weak'
            elif 50 <= rec.score < 80:
                rec.mastery_status = 'progressing'
            else:
                rec.mastery_status = 'mastered'
    
    
    @api.model_create_multi
    def create(self, vals_list):
        records = super(StudySession, self).create(vals_list)
        
        for record in records:
            if record.score < 50 or record.time_spent < 0.50:
                student = record.student_id
                if student:
                    new_score = max(0, student.productivity_score - 10)
                    student.write({'productivity_score': new_score})
                    
                    self.env['mail.activity'].create({
                        'res_id': record.id, 
                        'res_model_id': self.env['ir.model']._get('study.session').id,
                        'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                        'summary': _('Critical Revision Required: %s') % record.topic,
                        'note': _('System Alert! Student scored %s%% with only %s hours spent on this topic.') % (record.score, record.time_spent),
                        'date_deadline': fields.Date.context_today(self),
                        'user_id': self.env.user.id,
                    })
                    
        return records
    
    
    @api.constrains('student_id', 'date', 'time_spent')
    def _check_daily_hours_limit(self):
        for rec in self:
            if rec.student_id and rec.date:
                domain = [
                    
                    ('student_id','=', rec.student_id.id),
                    ('date','=', rec.date),
                    ('id','!=', rec.id),
                ]
                
                existing_hours = sum(self.search(domain).mapped('time_spent'))
                total_hours = existing_hours + rec.time_spent
                
                if total_hours > 24.0:
                    raise ValidationError(_(
                        "System Burnout Guardrail Blocked! Student '%s' is trying to log %.2f hours on %s. "
                        "A day only has 24 hours. Optimize recovery protocols!"
                    ) % (rec.student_id.name, total_hours, rec.date))
    
    def write(self,vals):
        for rec in self:
            if rec.state in ['approved','locked'] and 'state' not in vals:
                raise UserError(_("Security Lock Triggered! Approved or Locked sessions cannot be modified."))
        return super(StudySession,self).write(vals)
    
    def unlink(self):
        for rec in self:
            if rec.state in ['approved', 'locked']:
                raise UserError(_("Security Lock Triggered! You cannot delete an Approved or Locked session."))
        return super(StudySession, self).unlink()
    
    def action_submit(self):
        self.write({'state':'submitted'})
        
    def action_approved(self):
        self.write({'state':'approved'})
    
    def action_lock(self):
        self.write({'state':'locked'})
    
    def action_reset_to_draft(self):
        for rec in self:
            rec.write({'state': 'draft'})
            rec.message_post(body=_("🔓 <b>Record Unlocked:</b> Session has been reset to <b>Draft</b> stage by the Manager for modifications."))
    
    
    @api.constrains('time_spent','score')
    def _check_logical_data_boundaries(self):
        for session in self:
            if session.time_spent > 16.0:
                raise ValidationError(_(
                    "⚠️ Human Limitation Warning: You logged %s hours in a single session. "
                    "Continuous high-density focus over 16 hours is mathematically impossible without cognitive fatigue!"
                )% session.time_spent)
    
    @api.constrains('date','student_id','course_id')
    def _prevent_same_day_duplicate_course_collision(self):
        for session in self:
            
            collision_records = self.search([
                
                ('id', '!=', session.id), 
                ('student_id', '=', session.student_id.id),
                ('course_id', '=', session.course_id.id),
                ('date', '=', session.date)
            ])
            
            if collision_records:
                raise ValidationError(_(
                    "⚔️ Data Collision Detected! Student '%s' has already registered a cognitive session "
                    "for course '%s' on %s. Please update the existing session rather than creating a duplicate log pipeline."
                ) % (session.student_id.name, session.course_id.title, session.date))