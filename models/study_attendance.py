from odoo import models,fields,api,_
from odoo.exceptions import ValidationError

class StudyAttendance(models.Model):
    _name = 'study.attendance'
    _description = 'Student Daily Attendance Registry'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'
    
    student_id = fields.Many2one('study.student', string="Student", required=True, default=lambda self: self._default_student(), tracking=True)
    date = fields.Date(string="Attendance Date", default=fields.Date.context_today, required=True, tracking=True)
    security_code = fields.Char(string="Daily Verification Passcode", required=True)
    time_spent = fields.Float(string="Hours Logged Today", compute="_compute_daily_session_hours", tracking=True)
    state = fields.Selection([
        ('draft', 'Pending Approval'),
        ('approved', 'Verified & Present'),
        ('rejected', 'Rejected')
    ], string="Status", default='draft', tracking=True)
    
    def _default_student(self):
        student = self.env['study.student'].search([('user_id', '=', self.env.user.id)], limit=1)
        return student.id if student else False
    
    
    @api.depends('date','student_id')
    def _compute_daily_session_hours(self):
        for rec in self:
            if rec.student_id and rec.date:
                sessions = self.env['study.session'].search([
                    
                    ('student_id', '=', rec.student_id.id),
                    ('date', '=', rec.date)
                ])
                rec.time_spent = sum(sessions.mapped('time_spent'))
            else:
                rec.time_spent = 0.0
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self._context.get('bypass_security_check'):
                continue
            
            student_id = vals.get('student_id')
            attendance_date = vals.get('date', fields.Date.context_today(self))
            
            if not student_id:
                raise ValidationError(_("🛑 No Student Profile linked to your user account! Contact Admin."))
            
            student = self.env['study.student'].browse(student_id)
            if vals.get('security_code') != student.attendance_secret_code:
                raise ValidationError(_("🛑 Invalid Personal Passcode! Please enter your correct code."))
            
            existing_attendance = self.search([
                
                ('student_id', '=', student_id),
                ('date', '=', attendance_date)
            ])
            
            if existing_attendance:
                raise ValidationError(_("🔒 24-Hour Lock Alert: Your attendance for today (%s) has already been logged. You cannot re-submit multiple entries within 24 hours!") % attendance_date)
        
        return super(StudyAttendance, self).create(vals_list)
    
    def action_approve_attendance(self):
        self.write({'state': 'approved'})
        self.message_post(body=_("🎯 Attendance marked as <b>Verified & Present</b> by Manager."))

    def action_reject_attendance(self):
        self.write({'state': 'rejected'})