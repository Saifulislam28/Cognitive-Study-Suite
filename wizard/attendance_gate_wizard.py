from odoo import models,fields,api,_
from odoo.exceptions import ValidationError

class AttendanceGateWizard(models.TransientModel):
    _name = 'attendance.gate.wizard'
    _description = 'Quick Check-In Gate'
    
    security_code = fields.Char(string="Enter Your Security Code", required=True)
    
    def action_quick_check_in(self):
        
        student = self.env['study.student'].search([('user_id', '=', self.env.user.id)], limit=1)
        if not student:
            raise ValidationError(_("No Student Profile linked to your account."))
        
        if self.security_code != student.attendance_secret_code:
            raise ValidationError(_("🛑 Invalid Personal Passcode! Please enter your correct code."))
        
        self.env['study.attendance'].sudo().create({
            
            'student_id': student.id,
            'security_code': self.security_code,
            'date': fields.Date.context_today(self)
        })
        
        return self.env.ref('cognitive_study_suite.action_study_attendance_real').sudo().read()[0]