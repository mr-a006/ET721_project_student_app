## ET721_project_student_app
## Student Learning Management App - Aqeel Hussain

## Introduction
The Student Learning Management App is an app that can be used for students to utilize the opportunity for organizing their tasks, blogs, and images altogether in one app.

## Project structure
- static/style.css
- templates/blog_detail.html
- templates/blogs.html
- templates/dashboard.html
- templates/edit_blog.html
- templates/edit_task.html
- templates/images.html
- templates/login.html
- templates/signup.html
- templates/tasks.html
- .gitignore
- app.py
- README.md
- requirements.txt

## Development process, Explanation of each file and their features
- Doing the development process took time. I had to constantly add features slowly and test them one by one to see which worked, which did not, and which needed fixing. style.css is used for controlling the website's appearance. blog_detail.html is used for displaying blog posts and allows users to either like, comment, edit, or delete their blogs. blogs.html is used for displaying blog posts and allowing users to either create, edit, or delete their blogs. dashboard.html is used for providing the main navigation page for users to go to either tasks, blogs, or images. edit_blog.html is used for allowing users to update the title, content, and category of their blog posts. edit_task.html is used for allowing users to update the details, categories, and due dates of their tasks. images.html is used for allowing users to upload, view, download, and delete their images. login.html is used to provide a form for existing users to log into their accounts. signup.html is used to provide a form for new users to create their accounts. tasks.html is used for allowing users to create, view, mark, edit, and delete their tasks. .gitignore is to prevent any private and unnecessary files from being committed. app.py is used to control the app, handle users actions, and connect to the MySQL database. requirements.txt is used to list the packages required for the app to function. Despite the long development process, the app would eventually come together to work together in development, files, and features.

## All routes in app.py
- / (index)
- /signup (signup)
- /login (login)
- /dashboard (dashboard)
- /tasks (tasks)
- /edit_task/<int:task_id> (edit_task)
- /complete_task/<int:task_id> (complete_task)
- /delete_task/<int:task_id> (delete_task)
- /blogs (blogs)
- /blog/<int:blog_id> (blog_detail)
- /edit_blog/<int:blog_id> (edit_blog)
- /delete_blog/<int:blog_id> (delete_blog)
- /add_comment/<int:blog_id> (add_comment)
- /like_blog/<int:blog_id> (like_blog)
- /images (images)
- /delete_image/<int:image_id> (delete_image)
- /logout (logout)
- file_too_large (error handler)

## Components (databases and tables) in the App and their implementation
- Database: student_learning_app
- Uses a MySQL database to store all information used by the app.

- Table: users
- Stores users account information. Handles users registration, login, and password for authentication.

- Table: tasks
- Stores users to-do lists. Allows users to create, view, mark, edit, and delete their tasks.

- Table: blogs
- Stores users blog posts. Allows users to create, edit, or delete their blogs.

- Table: comments
- Stores users comments. Allows users to comment on blog posts.

- Table: likes
- Stores users likes. Allows users to like and unlike blog posts.

- Table: images
- Stores users images. Allows users to upload, view, download, and delete their images.