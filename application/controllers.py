from flask import Flask, render_template, redirect, request, url_for, flash, session, get_flashed_messages
from flask import current_app as app
from sqlalchemy import or_
from .models import *
from .database import db
from datetime import datetime
import os

#Upload folder for resumes
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'resumes')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


#Helper FunCtion
def current_user():
    uid = session.get("user_id")
    return User.query.get(uid) if uid else None


def require_login():
    user = current_user()
    return user if user else redirect("/login")


def require_student():
    user = current_user()
    if not user:
        return None, redirect("/login")
    student = Student.query.filter_by(user_id=user.id).first()
    if not student:
        flash("Unauthorized!", "danger")
        return None, redirect("/student")
    return student, None


def require_company():
    user = current_user()
    if not user:
        return None, redirect("/login")
    company = Company.query.filter_by(user_id=user.id).first()
    if not company:
        flash("Unauthorized!", "danger") 
        return None, redirect("/company")
    return company, None

#Landing Page
@app.route("/", methods=['GET', 'POST'])
def homepage():
    return render_template("landing.html")

#Login
@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        this_user = User.query.filter_by(username=username).first()

        if not this_user:
            return render_template("not_exists.html")

        if this_user.password != password:
            return render_template("incorrect_p.html")

        # check if blocked
        if this_user.blocked:
            flash("Oh No your account has been blacklisted by the admin!!!", "danger")
            return redirect("/login")

        # check if company is approved
        if this_user.type == "company":
            company = Company.query.filter_by(user_id=this_user.id).first()
            if company and not company.approved:
                flash("Your company registration is pending admin approval!", "warning")
                return redirect("/login")

        session["user_id"] = this_user.id

        if this_user.type == "admin":
            return redirect("/admin")
        elif this_user.type == "company":
            return redirect("/company")
        else:
            return redirect("/student")

    return render_template("login.html")

#Logout
@app.route("/logout")
def logout():
    get_flashed_messages()
    session.clear()
    return redirect("/login")

#regeistr - Student 
@app.route("/register/student", methods=['GET', 'POST'])
def register_student():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        department = request.form.get("department")
        cgpa = request.form.get("cgpa")

        if User.query.filter_by(username=username).first():
            return render_template("already_exists.html")

        new_user = User(username=username, password=password, type="student")
        db.session.add(new_user)
        db.session.commit()

        new_student = Student(user_id=new_user.id, name=name, email=email, phone=phone, department=department, cgpa=cgpa)
        db.session.add(new_student)
        db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect("/login")

    return render_template("register_student.html")


#register - Company
@app.route("/register/company", methods=['GET', 'POST'])
def register_company():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        company_name = request.form.get("company_name")
        email = request.form.get("email")
        hr_contact = request.form.get("hr_contact")
        website = request.form.get("website")
        description = request.form.get("description")

        if User.query.filter_by(username=username).first():
            return render_template("already_exists.html")

        new_user = User(username=username, password=password, type="company")
        db.session.add(new_user)
        db.session.commit()

        new_company = Company(user_id=new_user.id, company_name=company_name, email=email,hr_contact=hr_contact, website=website, description=description, approved=False)
        db.session.add(new_company)
        db.session.commit()

        flash("Company registered!!!!! Please wait for admin approval befrore logging in.....", "info")
        return redirect("/login")

    return render_template("register_company.html")


#admin dashboard
@app.route("/admin")
def admin_dash():
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    q=request.args.get("q", "").strip()
    #basic admin page data showing
    if q == "":
        companies = Company.query.join(User).filter(Company.approved==True, User.blocked==False).all()
        pending_companies = Company.query.filter_by(approved=False).all()
        students = Student.query.join(User).filter(User.blocked == False).all()
        blacklisted_students = Student.query.join(User).filter(User.blocked == True).all()
        blacklisted_companies = Company.query.join(User).filter(User.blocked == True).all()
        approved_drives = Drive.query.filter_by(status="Approved").all()
        closed_drives = Drive.query.filter(Drive.status.in_(["Closed","Cancelled"])).all()
        all_applications = Application.query.all()
    #handling the search feature
    else:
        like = f"%{q}%"
        companies = Company.query.join(User).filter(
            Company.approved == True, User.blocked==False,
            or_(Company.company_name.ilike(like), Company.email.ilike(like))
        ).all()
        pending_companies = Company.query.filter(
            Company.approved == False,
            or_(Company.company_name.ilike(like), Company.email.ilike(like))
        ).all()
        students = Student.query.join(User).filter(
            User.blocked == False,
            or_(Student.name.ilike(like), Student.email.ilike(like), Student.phone.ilike(like))
        ).all()
        blacklisted_students = Student.query.join(User).filter(User.blocked == True).all()
        blacklisted_companies = Company.query.join(User).filter(User.blocked == True).all()
        approved_drives = Drive.query.filter_by(status="Approved").all()
        closed_drives = Drive.query.filter(Drive.status.in_(["Closed","Cancelled"])).all()
        all_applications = Application.query.all()

    #stats for dashboard cards
    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_drives = Drive.query.count()
    total_applications = Application.query.count()

    return render_template("admin_dash.html",
        this_user=user,
        companies=companies,
        pending_companies=pending_companies,
        students=students,
        blacklisted_students=blacklisted_students,
        blacklisted_companies=blacklisted_companies,
        approved_drives=approved_drives,
        closed_drives=closed_drives,
        all_applications=all_applications,
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        q=q)



#Admin approving company
@app.route("/approve_company/<int:id>")
def approve_company(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    company = Company.query.get_or_404(id)
    company.approved = True
    db.session.commit()
    flash("Company approved!", "success")
    return redirect("/admin")



#Admin rejecting company
@app.route("/reject_company/<int:id>")
def reject_company(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    company = Company.query.get_or_404(id)
    comp_user = User.query.get(company.user_id)
    db.session.delete(company)
    db.session.delete(comp_user)
    db.session.commit()
    flash("Company rejected and removed!", "danger")
    return redirect("/admin")


#Admin Close Drive
@app.route("/close_drive/<int:id>")
def close_drive(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    drive = Drive.query.get_or_404(id)
    drive.status = "Closed"
    db.session.commit()
    flash("Drive marked as closed!", "warning")
    return redirect("/admin")



#Admin Blacklist Student
@app.route("/blacklist_student/<int:id>")
def blacklist_student(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    student = Student.query.get_or_404(id)
    stu_user = User.query.get(student.user_id)
    stu_user.blocked = True
    db.session.commit()
    flash("Student is now blacklisted!", "danger")
    return redirect("/admin")


@app.route("/unblacklist_student/<int:id>")
def unblacklist_student(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    student = Student.query.get_or_404(id)
    stu_user = User.query.get(student.user_id)
    stu_user.blocked = False
    db.session.commit()
    flash("Student is now unblacklisted!", "success")
    return redirect("/admin")



#Admin Blacklist Company
@app.route("/blacklist_company/<int:id>")
def blacklist_company(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    company = Company.query.get_or_404(id)
    comp_user = User.query.get(company.user_id)
    comp_user.blocked = True

    #Removes all the drives of that company
    drives = Drive.query.filter_by(company_id=company.id).all()
    for d in drives:
        d.status = "Cancelled"

    db.session.commit()
    flash("Company blacklisted and all of its drives has now been cancelled!", "danger")
    return redirect("/admin")


@app.route("/unblacklist_company/<int:id>")
def unblacklist_company(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    company = Company.query.get_or_404(id)
    comp_user = User.query.get(company.user_id)
    comp_user.blocked = False
    db.session.commit()
    flash("Company unblacklisted!", "success")
    return redirect("/admin")

#Admin View Application
@app.route("/admin/view_application/<int:id>")
def admin_view_application(id):
    user = current_user()
    if not user or user.type != "admin":
        return redirect("/login")

    application = Application.query.get_or_404(id)
    return render_template("view_application.html", application=application, this_user=user)



#Company Dashboard
@app.route("/company")
def company_dash():
    #Checks if the current user is company or not
    company, err = require_company()
    if err:
        return err

    user = current_user()

    upcoming_drives = Drive.query.filter(
        Drive.company_id == company.id,
        Drive.status =="Approved"
    ).all()

    closed_drives = Drive.query.filter(
        Drive.company_id == company.id,
        Drive.status.in_(["Closed", "Cancelled"])
    ).all()

    return render_template("company_dash.html",
        this_user=user,
        company=company,
        upcoming_drives=upcoming_drives,
        closed_drives=closed_drives)


#Company creates drive
@app.route("/create_drive", methods=['GET', 'POST'])
def create_drive():
    #checks if the current user is company or not
    company, err = require_company()
    if err:
        return err

    #checks if company is approved
    if not company.approved:
        flash("Your company must be approved by admin before creating drives!", "danger")
        return redirect("/company")

    if request.method == "POST":
        drive_name = request.form.get("drive_name")
        job_title = request.form.get("job_title")
        description = request.form.get("description")
        salary = request.form.get("salary")
        location = request.form.get("location")
        eligibility = request.form.get("eligibility")
        deadline = request.form.get("deadline")

        new_drive = Drive(
            company_id=company.id,
            drive_name=drive_name,
            job_title=job_title,
            description=description,
            salary=salary,
            location=location,
            eligibility=eligibility,
            deadline=deadline,
            status="Approved"
        )
        db.session.add(new_drive)
        db.session.commit()

        flash("Drive created and is now live", "info")
        return redirect("/company")

    return render_template("create_drive.html", company=company, this_user=current_user())



#Company edit drive
@app.route("/edit_drive/<int:id>", methods=['GET', 'POST'])
def edit_drive(id):
    company, err = require_company()
    if err:
        return err

    drive = Drive.query.get_or_404(id)

    # make sure this drive belongs to this company
    if drive.company_id != company.id:
        flash("Unauthorized!", "danger")
        return redirect("/company")

    if request.method == "POST":
        drive.drive_name = request.form.get("drive_name")
        drive.job_title = request.form.get("job_title")
        drive.description = request.form.get("description")
        drive.salary = request.form.get("salary")
        drive.location = request.form.get("location")
        drive.eligibility = request.form.get("eligibility")
        drive.deadline = request.form.get("deadline")

        db.session.commit()
        flash("Drive updated!", "success")
        return redirect("/company")

    return render_template("edit_drive.html", drive=drive, this_user=current_user())



#Company Delete Drive
@app.route("/delete_drive/<int:id>")
def delete_drive(id):
    company, err = require_company()
    if err:
        return err

    drive = Drive.query.get_or_404(id)

    if drive.company_id != company.id:
        flash("Unauthorized!", "danger")
        return redirect("/company")

    db.session.delete(drive)
    db.session.commit()
    flash("Drive deleted!", "danger")
    return redirect("/company")



#Company Close Drive
@app.route("/company/close_drive/<int:id>")
def company_close_drive(id):
    company, err = require_company()
    if err:
        return err

    drive = Drive.query.get_or_404(id)

    if drive.company_id != company.id:
        flash("Unauthorized!", "danger")
        return redirect("/company")

    drive.status = "Closed"
    db.session.commit()
    flash("Drive closed!", "warning")
    return redirect("/company")



#Company View Applications for a Drive
@app.route("/drive_applications/<int:drive_id>")
def drive_applications(drive_id):
    company, err = require_company()
    if err:
        return err

    drive = Drive.query.get_or_404(drive_id)

    if drive.company_id != company.id:
        flash("Unauthorized!", "danger")
        return redirect("/company")

    applications = Application.query.filter_by(drive_id=drive.id).all()

    return render_template("drive_applications.html",
        drive=drive, applications=applications, this_user=current_user())



#Company Review Application from students
@app.route("/review_application/<int:id>", methods=['GET', 'POST'])
def review_application(id):
    company, err = require_company()
    if err:
        return err

    application = Application.query.get_or_404(id)

    #check this application belongs to a drive of this company
    drive = Drive.query.get(application.drive_id)
    if drive.company_id != company.id:
        flash("Unauthorized!", "danger")
        return redirect("/company")

    if request.method == "POST":
        new_status = request.form.get("status")
        interview_type = request.form.get("interview_type")
        remark = request.form.get("remark")

        application.status = new_status
        application.interview_type = interview_type
        application.remark = remark

        db.session.commit()
        flash("Application status updated!", "success")
        return redirect("/drive_applications/" + str(drive.id))

    return render_template("review_application.html",
        application=application, drive=drive, this_user=current_user())



#Student Dashboard
@app.route("/student")
def student_dash():
    student, err = require_student()
    if err:
        return err

    user = current_user()

    # show only approved drives from non-blocked companies
    approved_drives = Drive.query.join(Company).join(User).filter(
        Drive.status == "Approved",
        User.blocked == False
    ).all()

    # student's applied drives
    my_applications = Application.query.filter_by(student_id=student.id).all()

    # approved companies list
    companies = Company.query.filter_by(approved=True).join(User).filter(User.blocked == False).all()

    return render_template("student_dash.html",
        this_user=user,
        student=student,
        approved_drives=approved_drives,
        my_applications=my_applications,
        companies=companies)



# STUDENT - View Drive Details
@app.route("/drive_details/<int:id>")
def drive_details(id):
    user = current_user()
    if not user:
        return redirect("/login")

    drive = Drive.query.get_or_404(id)

    # check if student already applied
    already_applied = False
    if user.type == "student":
        student = Student.query.filter_by(user_id=user.id).first()
        if student:
            existing = Application.query.filter_by(student_id=student.id, drive_id=drive.id).first()
            if existing:
                already_applied = True

    return render_template("drive_details.html",
        drive=drive, this_user=user, already_applied=already_applied)



# STUDENT - Apply for Drive
@app.route("/apply_drive/<int:drive_id>")
def apply_drive(drive_id):
    student, err = require_student()
    if err:
        return err

    drive = Drive.query.get_or_404(drive_id)

    # check if drive is approved
    if drive.status != "Approved":
        flash("This drive is not accepting applications!", "danger")
        return redirect("/student")

    # prevent duplicate application
    existing = Application.query.filter_by(student_id=student.id, drive_id=drive.id).first()
    if existing:
        flash("You have already applied for this drive!", "danger")
        return redirect("/student")

    new_application = Application(
        student_id=student.id,
        drive_id=drive.id,
        date_applied=datetime.now().strftime("%Y-%m-%d"),
        status="Applied"
    )
    db.session.add(new_application)
    db.session.commit()

    flash("Applied successfully!", "success")
    return redirect("/student")



#STUDENT - Application History
@app.route("/student_history")
def student_history():
    student, err = require_student()
    if err:
        return err

    applications = Application.query.filter_by(student_id=student.id).all()

    return render_template("student_history.html",
        student=student, applications=applications, this_user=current_user())



#STUDENT - Edit Profile
@app.route("/edit_profile", methods=['GET', 'POST'])
def edit_profile():
    student, err = require_student()
    if err:
        return err

    this_user = current_user()

    if request.method == "POST":
        student.name = request.form.get("name")
        student.email = request.form.get("email")
        student.phone = request.form.get("phone")
        student.department = request.form.get("department")
        student.cgpa = request.form.get("cgpa")

        new_pass = request.form.get("password")
        if new_pass and new_pass.strip():
            this_user.password = new_pass

        # handle resume upload
        resume = request.files.get("resume")
        if resume and resume.filename != "":
            filename = student.name.replace(" ", "_") + "_resume_" + resume.filename
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            resume.save(filepath)
            student.resume_path = "resumes/" + filename

        db.session.commit()
        flash("Profile updated!", "success")
        return redirect("/student")

    return render_template("edit_profile.html", student=student, this_user=this_user)



#VIEW COMPANY DETAILS (Student)
@app.route("/company_details/<int:id>")
def company_details(id):
    user = current_user()
    if not user:
        return redirect("/login")

    company = Company.query.get_or_404(id)
    drives = Drive.query.filter_by(company_id=company.id, status="Approved").all()

    return render_template("company_details.html",
        company=company, drives=drives, this_user=user)



#VIEW RESUME (for company reviewing)
@app.route("/view_resume/<int:student_id>")
def view_resume(student_id):
    user = current_user()
    if not user:
        return redirect("/login")

    if user.type != "company":
        flash("Please login with your respective account first", "warning")
        return redirect("/")
    
    student = Student.query.get_or_404(student_id)
    if student.resume_path:
        return redirect(url_for('static', filename=student.resume_path))
    else:
        flash("No resume uploaded by this student.", "warning")
        return redirect(request.referrer or "/")
