<div class="hero-section">
  <h1><i class="fas fa-hexagon" style="margin-right: 0.5rem;"></i>Workspaces</h1>
</div>
</div>


## Workspace context

When you have access to multiple workspaces, you can easily switch between them using the workspace selector menu in the top-left corner of the screen. This dropdown menu lets you quickly navigate between all workspaces where you have access.

![Workspace Switcher](../assets/images/workspaces/workspace_switcher.png)



## Create new workspaces

You can create new workspaces if you're:

- **Organization Admin or Owner**: Click the ⊕ button in the workspace selector menu
- **Workspace Admin**: Users who are Admins of at least one existing workspace can also create new workspaces

## Duplicate a workspace

From your organization's **Workspaces** page, click **Duplicate** on a workspace to create a copy of it in the same organization. You can duplicate a workspace if you can create workspaces in the organization and you are an **Admin** of the workspace (or an Admin or Owner of the organization).

Organization Admins and Owners can duplicate any workspace of their organization, including its connection secrets, even if they are not a member of it.

In the dialog, choose the new workspace's name and countries, and which resources to copy: files, the workspace database, datasets, connections (with or without their secrets), pipelines and web apps. Connection secrets are left out and only the latest version of each dataset is copied, unless you choose otherwise. The workspace database can only be copied while nothing is connected to it: close the notebooks, pipelines and tools using it first. The copy runs in the background and shows each step's progress, then lists what you should check in the new workspace; **Show details** displays the full log. You can close the dialog: a banner above the workspace list shows the copy until it finishes, and **View progress** opens it again. You can have one copy running at a time: start the next one once the current one is done.

Some things are not copied:

- **Members**: you are the only member of the new workspace, and the creator of everything copied into it.
- **Pipeline schedules**: copied pipelines must be scheduled again, so they don't start running before you've checked them.
- **Web app subdomains and custom domains**: public web app URLs change.

## Workspace home

You can use the workspace home page to explain the workspace purpose, document the data and processes of the workspace, or add useful links to external resources. 

![Workspace Home](../assets/images/workspaces/home.png){ width="70%" }

If you have the **Editor** or  **Admin** role within the workspace, you can change the homepage content by clicking **Edit**. 

## General configuration

If you're a workspace Admin, you can use the **Administration** option to manage your workspace.

![Workspace Admin Access](../assets/images/workspaces/workspace_admin.png)

In the general configuration, you can change the workspace name and define the associated countries. These settings help identify your workspace across the platform.

Administrators can also block AI on a workspace that holds sensitive data, see [Blocking AI on a workspace](ai.md#blocking-ai-on-a-workspace).

![Workspace general settings](../assets/images/workspaces/workspace_general.png)

### Docker image configuration

All code execution in OpenHEXA (pipelines, notebooks, and more) takes place within Docker containers. Each workspace can specify a custom Docker image that defines the runtime environment, including pre-installed packages and dependencies.

The workspace image setting lets you select which Docker image will be used as the execution environment. The specified image ID will be pulled from Bluesquare's Docker Hub repository.

!!! info "Custom images"
    To request a custom Docker image for your workspace:
    
    1. Contact the OpenHEXA team with your requirements:
       - Email: openhexa@bluesquarehub.com
       - Include details about required packages and dependencies
    2. We'll create and publish an optimized image.
    3. You can then select it in your workspace settings.
    
    In the future, we plan to provide more self-service options for image customization.

!!! tip "Default image"
    If you don't specify a custom image, the workspace uses the standard OpenHEXA image, which includes common data science packages like pandas, numpy, scikit-learn, and more.

![Workspace image settings](../assets/images/workspaces/workspace_image.png)

### Workspace configuration
As a workspace Admin, you can define configuration properties: **named key-value pairs** that your notebooks and pipelines can read with the OpenHEXA SDK to control runtime behavior (for example, toggling features, setting default parameters, or pointing to external resources). This lets you adapt logic per workspace without changing code.

Typical uses include:

- Feature flags (enable or disable capabilities per workspace)
- Default parameters (for example, default dataset IDs or country codes)
- External URLs or identifiers used by jobs

!!! warning "Use for configuration only"
    Store secrets and credentials in the dedicated [Connections](connections.md) feature rather than in configuration properties.


![Workspace configuration properties](../assets/images/workspaces/workspace_configuration.png)

## Members
### Add or invite members
As a workspace **Admin**, you can invite users to join your workspace. You can invite both existing OpenHEXA users (who may be working in other workspaces) and new users who haven't used the platform before.

To invite users:

- **For existing users**: Search by their name.
- **For new users**: Enter their email address.
- Select their role in the workspace (**Admin**, **Editor**, or **Viewer**).
- Select the **Invitation language** (English or French). New users receive the invitation email in this language, and it becomes the default language of their account. Existing users always receive emails in their own language.

The invited users will receive an email invitation to join the workspace, which you'll see in the **Pending and Declined Invitations** section. Once they accept, they'll have access according to their assigned role.


### Roles and permissions

A user's role determines what actions they can take within a workspace. Each section of this user manual includes role-specific information to help you understand what actions are available to you.

The following table summarizes the permissions for each role:

| Features | Viewers | Editors | Admins |
|----------|---------|---------|--------|
| Read and download files | ✅ | ✅ | ✅ |
| Write files | ❌ | ✅ | ✅ |
| View database content | ✅ | ✅ | ✅ |
| View database credentials | ❌ | ✅ | ✅ |
| Write to database | ❌ | ✅ | ✅ |
| Regenerate database password | ❌ | ❌ | ✅ |
| Read and download datasets | ✅ | ✅ | ✅ |
| Write datasets | ❌ | ✅ | ✅ |
| Use connections | ❌ | ✅ | ✅ |
| Manage connections | ❌ | ❌ | ✅ |
| Launch pipelines | ✅ | ✅ | ✅ |
| Create pipelines | ❌ | ✅ | ✅ |
| Use notebooks | ❌ | ✅ | ✅ |
| Update workspace description | ❌ | ✅ | ✅ |
| Manage and invite users | ❌ | ❌ | ✅ |


## Database
### Regenerate the workspace database password

When you create a workspace, a **relational database is automatically provisioned** with a username and password.

If the password is compromised, you can invalidate it and create a new one in the settings section.


## Archive
Admins can also archive the workspace. Click **Archive**.

Archiving a workspace also takes its web apps offline, including public ones and those on a custom domain: visitors get a "page not found" error.